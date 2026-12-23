import ast
import json
import math
import operator

from .models import CodeAnalysis, ConstructInfo, FunctionInfo, SyntaxDiagnostic, TableBlock, TraceResponse, TraceStep, VariableChange, VariableInfo


class SourceSyntaxError(Exception):
    def __init__(self, diagnostic: SyntaxDiagnostic):
        self.diagnostic = diagnostic
        super().__init__(diagnostic.message)


def parse_source(source: str) -> tuple[ast.Module, dict]:
    try:
        tree = ast.parse(source)
    except (SyntaxError, IndentationError, TabError) as exc:
        diagnostic = SyntaxDiagnostic(
            message=exc.msg or str(exc), line=exc.lineno, column=exc.offset,
            end_line=getattr(exc, "end_lineno", None), end_column=getattr(exc, "end_offset", None),
        )
        raise SourceSyntaxError(diagnostic) from exc

    functions: list[FunctionInfo] = []
    variables: dict[str, list[int]] = {}
    constructs: list[ConstructInfo] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)]
            if node.args.vararg:
                args.append(node.args.vararg.arg)
            if node.args.kwarg:
                args.append(node.args.kwarg.arg)
            functions.append(FunctionInfo(name=node.name, parameters=args, start_line=node.lineno, end_line=getattr(node, "end_lineno", None)))
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for name in (n for n in ast.walk(target) if isinstance(n, ast.Name)):
                    variables.setdefault(name.id, []).append(node.lineno)
            constructs.append(ConstructInfo(kind="assignment", description="Assigns or updates a value", start_line=node.lineno, end_line=getattr(node, "end_lineno", None)))
        kind = "loop" if isinstance(node, (ast.For, ast.AsyncFor, ast.While)) else "condition" if isinstance(node, ast.If) else "return" if isinstance(node, ast.Return) else "call" if isinstance(node, ast.Call) else None
        if kind:
            constructs.append(ConstructInfo(kind=kind, description=kind.capitalize(), start_line=getattr(node, "lineno", None), end_line=getattr(node, "end_lineno", None)))
    analysis = CodeAnalysis(
        status="valid",
        functions=functions,
        variables=[VariableInfo(name=name, role="Assigned or updated in the snippet", assigned_at_lines=lines) for name, lines in variables.items()],
        constructs=constructs,
    )
    summary = {"functions": [item.model_dump() for item in functions], "variables": [item.model_dump() for item in analysis.variables], "constructs": [item.model_dump() for item in constructs]}
    return tree, {"analysis": analysis, "ast_summary": summary}


def line_by_line_table(source: str, tree: ast.Module) -> TableBlock | None:
    """Describe each meaningful source line from AST facts without evaluating it."""
    statements: dict[int, list[ast.stmt]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and hasattr(node, "lineno"):
            statements.setdefault(node.lineno, []).append(node)

    def expression(node: ast.AST | None) -> str:
        return ast.unparse(node) if node is not None else "the expression"

    def describe(node: ast.stmt) -> str:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            params = ", ".join(arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs))
            return f"Defines the function `{node.name}({params})`. Its indented body describes what happens when the function is called."
        if isinstance(node, ast.ClassDef):
            return f"Defines the class `{node.name}` and starts its indented class body."
        if isinstance(node, ast.Assign):
            targets = ", ".join(expression(target) for target in node.targets)
            return f"Evaluates `{expression(node.value)}` and assigns that value to `{targets}`."
        if isinstance(node, ast.AnnAssign):
            return f"Declares `{expression(node.target)}` with the type annotation `{expression(node.annotation)}`" + (f" and assigns `{expression(node.value)}`." if node.value else ".")
        if isinstance(node, ast.AugAssign):
            return f"Updates `{expression(node.target)}` using `{node.op.__class__.__name__}` with `{expression(node.value)}`."
        if isinstance(node, (ast.For, ast.AsyncFor)):
            return f"Starts a loop over `{expression(node.iter)}` and assigns each item to `{expression(node.target)}` before the indented body."
        if isinstance(node, ast.While):
            return f"Starts a loop that checks `{expression(node.test)}` before each pass through the indented body."
        if isinstance(node, ast.If):
            return f"Checks `{expression(node.test)}`; the indented branch runs when that condition is true."
        if isinstance(node, ast.Return):
            return f"Returns `{expression(node.value)}` from the current function." if node.value else "Returns from the current function without a value."
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            args = ", ".join(expression(arg) for arg in call.args)
            return f"Calls `{expression(call.func)}` with `{args}` as its argument(s)." if args else f"Calls `{expression(call.func)}` without positional arguments."
        if isinstance(node, ast.Expr):
            return f"Evaluates the expression `{expression(node.value)}`."
        if isinstance(node, (ast.With, ast.AsyncWith)):
            return "Enters the listed context manager(s); the indented body runs inside that managed context."
        if isinstance(node, ast.Try):
            return "Starts a guarded block. Python checks the matching exception handlers if an error is raised in its body."
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return f"Makes the imported name(s) available: `{expression(node)}`."
        if isinstance(node, ast.Raise):
            return f"Raises `{expression(node.exc)}` to signal an error." if node.exc else "Re-raises the current exception."
        if isinstance(node, ast.Assert):
            return f"Checks the condition `{expression(node.test)}` and raises an assertion error if it is false."
        if isinstance(node, ast.Pass):
            return "Provides an intentionally empty statement in this block."
        if isinstance(node, ast.Break):
            return "Exits the nearest enclosing loop."
        if isinstance(node, ast.Continue):
            return "Skips to the next pass through the nearest enclosing loop."
        if isinstance(node, ast.Delete):
            return f"Removes the binding or item referenced by `{', '.join(expression(item) for item in node.targets)}`."
        return f"Introduces the `{node.__class__.__name__}` statement and its indented body where present."

    rows: list[list[str]] = []
    for number, line in enumerate(source.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        descriptions = [describe(node) for node in statements.get(number, [])]
        if not descriptions:
            stripped = line.strip()
            if stripped == "else:":
                descriptions = ["Starts the alternative branch, which runs when the preceding condition was false."]
            elif stripped.startswith("elif "):
                descriptions = [f"Checks the next condition `{stripped[5:-1]}` if the earlier branch did not run."]
            elif stripped.startswith("except"):
                descriptions = ["Starts an exception-handling branch for the error type named here."]
            elif stripped == "finally:":
                descriptions = ["Starts cleanup code that runs after the try and exception-handling branches."]
            elif stripped.startswith("@"): 
                descriptions = ["Applies a decorator to the function or class defined below."]
            else:
                descriptions = ["Continues the multi-line statement that began on the preceding source line."]
        rows.append([str(number), line.rstrip(), " ".join(descriptions)])
    if not rows:
        return None
    return TableBlock(type="table", headers=["Line", "Code", "What this line means"], rows=rows)


def overview_from_ast(tree: ast.Module) -> str:
    """Create a conservative purpose overview if the small model omits one."""
    functions = [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    targets: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            nodes = node.targets if isinstance(node, ast.Assign) else [node.target]
            targets.extend(name.id for target in nodes for name in ast.walk(target) if isinstance(name, ast.Name))
    targets = list(dict.fromkeys(targets))
    calls = list(dict.fromkeys(
        node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else "a function"
        for node in ast.walk(tree) if isinstance(node, ast.Call)
    ))
    has_loop = any(isinstance(node, (ast.For, ast.AsyncFor, ast.While)) for node in ast.walk(tree))
    has_condition = any(isinstance(node, ast.If) for node in ast.walk(tree))
    parts: list[str] = []
    if functions:
        parts.append("defines " + ", ".join(f"`{name}`" for name in functions))
    if classes:
        parts.append("defines " + ", ".join(f"`{name}`" for name in classes))
    if targets:
        parts.append("assigns or updates " + ", ".join(f"`{name}`" for name in targets))
    if has_condition:
        parts.append("chooses a path by checking a condition")
    if has_loop:
        parts.append("repeats a block with a loop")
    if calls:
        parts.append("calls " + ", ".join(f"`{name}`" for name in calls))
    if not parts:
        return "This snippet contains Python statements whose purpose is described in the line-by-line table below."
    return "This snippet " + ", then ".join(parts) + ". The line-by-line table below explains how each statement contributes to that structure."


def infer_example_input(tree: ast.Module) -> dict[str, object] | None:
    """Build a small JSON example from literal defaults, hints, and AST usage only."""
    function = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
    if function is None:
        return None
    params = [*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs]
    positional = [*function.args.posonlyargs, *function.args.args]
    defaults_count = len(function.args.defaults)
    defaults: dict[str, object] = {}
    optional_names = {arg.arg for arg in positional[-defaults_count:]} if defaults_count else set()
    optional_names.update(arg.arg for arg, default in zip(function.args.kwonlyargs, function.args.kw_defaults) if default is not None)
    if defaults_count:
        for arg, default in zip(positional[-defaults_count:], function.args.defaults):
            try:
                sample = ast.literal_eval(default)
                json.dumps(sample, allow_nan=False)
                defaults[arg.arg] = sample
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                pass
    for arg, default in zip(function.args.kwonlyargs, function.args.kw_defaults):
        if default is not None:
            try:
                sample = ast.literal_eval(default)
                json.dumps(sample, allow_nan=False)
                defaults[arg.arg] = sample
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                pass
    values: dict[str, object] = {}
    returned = next((node.value for node in function.body if isinstance(node, ast.Return) and node.value is not None), None)
    parameter_names = {arg.arg for arg in params}

    def is_numeric_expression(node: ast.AST) -> bool:
        if isinstance(node, ast.Name):
            return node.id in parameter_names
        if isinstance(node, ast.Constant):
            return isinstance(node.value, (int, float)) and not isinstance(node.value, bool)
        if isinstance(node, ast.UnaryOp):
            return isinstance(node.op, (ast.UAdd, ast.USub)) and is_numeric_expression(node.operand)
        if isinstance(node, ast.BinOp):
            return isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod)) and is_numeric_expression(node.left) and is_numeric_expression(node.right)
        return False

    numeric_return = isinstance(returned, (ast.BinOp, ast.UnaryOp)) and is_numeric_expression(returned)

    def hinted_value(annotation: ast.expr | None) -> tuple[bool, object]:
        if annotation is None:
            return False, None
        if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
            for option in (annotation.left, annotation.right):
                known, sample = hinted_value(option)
                if known and sample is not None:
                    return True, sample
            return False, None
        if isinstance(annotation, ast.Name):
            return {
                "int": (True, 7), "float": (True, 7.5), "str": (True, "hello"),
                "bool": (True, True),
            }.get(annotation.id.lower(), (False, None))
        if not isinstance(annotation, ast.Subscript):
            return False, None
        base = annotation.value.id.lower() if isinstance(annotation.value, ast.Name) else annotation.value.attr.lower() if isinstance(annotation.value, ast.Attribute) else ""
        parts = annotation.slice.elts if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
        inner = [hinted_value(part) for part in parts]
        if base in {"list", "listtype", "sequence", "iterable", "set", "frozenset", "tuple"}:
            item = inner[0][1] if inner and inner[0][0] else 3
            return True, [item, item + 2] if isinstance(item, (int, float)) and not isinstance(item, bool) else [item]
        if base in {"dict", "mapping", "mutablemapping"}:
            key = inner[0][1] if inner and inner[0][0] else "sample"
            if isinstance(key, (list, dict, set)):
                key = "sample"
            value = inner[1][1] if len(inner) > 1 and inner[1][0] else 3
            return True, {key: value}
        if base in {"optional", "union"}:
            return next((item for item in inner if item[0] and item[1] is not None), (False, None))
        return False, None

    def usage_hint(name: str) -> str | None:
        for node in ast.walk(function):
            if isinstance(node, (ast.For, ast.AsyncFor)) and isinstance(node.iter, ast.Name) and node.iter.id == name:
                return "list"
            if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == name:
                return "dict" if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str) else "list"
        return None

    for arg in params:
        if arg.arg in defaults:
            values[arg.arg] = defaults[arg.arg]
            continue
        known, sample = hinted_value(arg.annotation)
        if known:
            values[arg.arg] = sample
        elif usage_hint(arg.arg) == "list":
            values[arg.arg] = [4, 1, 7]
        elif usage_hint(arg.arg) == "dict":
            values[arg.arg] = {"a": 1, "b": 2}
        elif numeric_return and arg.arg in {node.id for node in ast.walk(returned) if isinstance(node, ast.Name)}:
            values[arg.arg] = 5 + len(values) * 5
        elif arg.arg in optional_names:
            continue
        else:
            return None
    return values or None


def predict_find_max_trace(tree: ast.Module, source: str, input_data: object) -> TraceResponse | None:
    """Predict a trace for a recognized list-maximum AST shape; never interpret source code."""
    function = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
    if function is None or len(function.args.args) != 1:
        return None
    param = function.args.args[0].arg
    values = input_data.get(param) if isinstance(input_data, dict) else input_data
    if not isinstance(values, list) or len(values) > 12 or any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or isinstance(value, float) and not math.isfinite(value)
        for value in values
    ):
        return None

    def is_name(node: ast.AST, name: str) -> bool:
        return isinstance(node, ast.Name) and node.id == name

    guard = next((node for node in function.body if isinstance(node, ast.If)
                  and isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not)
                  and is_name(node.test.operand, param)), None)
    if guard is None or not any(isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and node.value.value is None for node in guard.body):
        return None
    guard_index = function.body.index(guard)
    initializer = next((node for node in function.body[guard_index + 1:] if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)), None)
    if initializer is None or not isinstance(initializer.value, ast.Subscript) or not is_name(initializer.value.value, param):
        return None
    accumulator = initializer.targets[0].id
    if not isinstance(initializer.value.slice, ast.Constant) or initializer.value.slice.value != 0:
        return None
    loop = next((node for node in function.body[guard_index + 1:] if isinstance(node, ast.For)
                 and isinstance(node.target, ast.Name) and isinstance(node.iter, ast.Subscript)
                 and is_name(node.iter.value, param) and isinstance(node.iter.slice, ast.Slice)
                 and isinstance(node.iter.slice.lower, ast.Constant) and node.iter.slice.lower.value == 1
                 and node.iter.slice.upper is None), None)
    if loop is None:
        return None
    inner = next((node for node in loop.body if isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                  and is_name(node.test.left, loop.target.id) and len(node.test.ops) == 1
                  and isinstance(node.test.ops[0], ast.Gt) and len(node.test.comparators) == 1
                  and is_name(node.test.comparators[0], accumulator)), None)
    if inner is None or not any(isinstance(node, ast.Assign) and any(is_name(target, accumulator) for target in node.targets) and is_name(node.value, loop.target.id) for node in inner.body):
        return None
    returns_accumulator = next((node for node in function.body if isinstance(node, ast.Return) and is_name(node.value, accumulator)), None)
    if returns_accumulator is None:
        return None

    source_lines = source.splitlines()
    steps: list[TraceStep] = []

    def shown(value: object) -> str:
        return json.dumps(value, ensure_ascii=False)

    def add(line: ast.AST, event: str, explanation: str, changes: list[VariableChange] | None = None) -> None:
        line_number = getattr(line, "lineno", None)
        steps.append(TraceStep(
            step_number=len(steps) + 1,
            line_number=line_number,
            code_excerpt=source_lines[line_number - 1].strip() if line_number and line_number <= len(source_lines) else None,
            event=event,
            variable_changes=changes or [],
            explanation=explanation,
        ))

    add(guard, "Check whether the list is empty", f"The example list has {len(values)} item(s), so the empty-list branch is predicted as {'taken' if not values else 'skipped'}.")
    if not values:
        empty_return = next(node for node in guard.body if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and node.value.value is None)
        add(empty_return, "Return None for an empty list", "No first item exists to compare, so the function's empty-list branch returns None.")
        output = "None"
    else:
        current = values[0]
        add(initializer, "Set the initial largest value", f"The first list item is {shown(current)}, so it becomes the starting value for `largest`.", [VariableChange(name=accumulator, before="not set", after=shown(current))])
        for candidate in values[1:]:
            add(loop, "Take the next list item", f"The next item from the supplied list is {shown(candidate)}.", [VariableChange(name=loop.target.id, before="previous item or not set", after=shown(candidate))])
            is_larger = candidate > current
            add(inner, "Compare the item with largest", f"The predicted comparison is {shown(candidate)} > {shown(current)}: {'true' if is_larger else 'false'}.")
            if is_larger:
                old = current
                current = candidate
                add(inner.body[0], "Update largest", f"Because the comparison is true, `largest` is predicted to change from {shown(old)} to {shown(current)}.", [VariableChange(name=accumulator, before=shown(old), after=shown(current))])
        add(returns_accumulator, "Return the largest value", f"After the list items are considered, the predicted return value is {shown(current)}.")
        output = shown(current)
    return TraceResponse(trace_kind="ast_pattern_prediction", status="ready", input_data=input_data, steps=steps, predicted_output=output, confidence="medium")


def predict_simple_arithmetic_trace(tree: ast.Module, source: str, input_data: object) -> TraceResponse | None:
    """Predict a return-only arithmetic function for primitive numeric inputs, without running source."""
    function = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
    if function is None or not function.args.args:
        return None
    body = [node for node in function.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str))]
    if len(body) != 1 or not isinstance(body[0], ast.Return) or not isinstance(body[0].value, ast.BinOp):
        return None
    returned = body[0]
    expression = returned.value
    parameters = [arg.arg for arg in function.args.args]
    operations = {
        ast.Add: (operator.add, "+"),
        ast.Sub: (operator.sub, "-"),
        ast.Mult: (operator.mul, "*"),
        ast.Div: (operator.truediv, "/"),
        ast.FloorDiv: (operator.floordiv, "//"),
        ast.Mod: (operator.mod, "%"),
    }
    if isinstance(input_data, dict):
        values = [input_data.get(name) for name in parameters]
    elif isinstance(input_data, list) and len(input_data) == len(parameters):
        values = input_data
    else:
        return None
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or isinstance(value, float) and not math.isfinite(value) for value in values):
        return None

    parameter_values = dict(zip(parameters, values))

    def predict_expression(node: ast.AST) -> tuple[object, str] | None:
        if isinstance(node, ast.Name) and node.id in parameter_values:
            return parameter_values[node.id], node.id
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value, json.dumps(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            operand = predict_expression(node.operand)
            if operand is None:
                return None
            symbol = "+" if isinstance(node.op, ast.UAdd) else "-"
            value = operand[0] if isinstance(node.op, ast.UAdd) else -operand[0]
            return value, f"({symbol}{operand[1]})"
        if not isinstance(node, ast.BinOp):
            return None
        operation = next((pair for kind, pair in operations.items() if isinstance(node.op, kind)), None)
        left = predict_expression(node.left)
        right = predict_expression(node.right)
        if operation is None or left is None or right is None:
            return None
        fn, symbol = operation
        try:
            value = fn(left[0], right[0])
        except (ArithmeticError, OverflowError, TypeError):
            return None
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value, f"({left[1]} {symbol} {right[1]})"

    predicted = predict_expression(expression)
    if predicted is None:
        return None
    result, expression_text = predicted

    lines = source.splitlines()
    call_args = ", ".join(f"{name}={json.dumps(value)}" for name, value in zip(parameters, values))
    call_step = TraceStep(
        step_number=1,
        line_number=function.lineno,
        code_excerpt=lines[function.lineno - 1].strip() if function.lineno <= len(lines) else None,
        event=f"Consider the example call `{function.name}({call_args})`",
        explanation=f"The function is considered with {', '.join(f'`{name}={json.dumps(value)}`' for name, value in zip(parameters, values))} as its arguments. The source code was not called.",
    )
    return_step = TraceStep(
        step_number=2,
        line_number=returned.lineno,
        code_excerpt=lines[returned.lineno - 1].strip() if returned.lineno <= len(lines) else None,
        event="Predict the arithmetic return value",
        variable_changes=[],
        explanation=f"The return expression `{expression_text}` combines the supplied numeric arguments; its predicted result is {json.dumps(result)}.",
    )
    return TraceResponse(trace_kind="ast_pattern_prediction", status="ready", input_data=input_data,
                         steps=[call_step, return_step], predicted_output=json.dumps(result, ensure_ascii=False), confidence="medium")

