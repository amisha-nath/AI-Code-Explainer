import ast
import pytest

from app import database
from app import main as api
from app import ollama
from app.analysis import (SourceSyntaxError, infer_example_input, parse_source,
                          predict_find_max_trace, predict_simple_arithmetic_trace)
from app.main import app
from app.models import CodeAnalysis, ComplexityEstimate, ExplanationResponse, TraceResponse
from fastapi.testclient import TestClient


@pytest.fixture
def local_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.initialize()
    return tmp_path


def test_ast_analysis_extracts_structure_without_execution():
    tree, data = parse_source("def total(values):\n    result = 0\n    for value in values:\n        result += value\n    return result\n")
    assert isinstance(tree, ast.Module)
    assert data["analysis"].functions[0].name == "total"
    assert {item.kind for item in data["analysis"].constructs} >= {"loop", "assignment", "return"}


def test_syntax_error_has_parser_location():
    with pytest.raises(SourceSyntaxError) as raised:
        parse_source("if True\n    pass\n")
    assert raised.value.diagnostic.line == 1
    assert raised.value.diagnostic.column is not None


def test_example_input_inference_uses_function_signature_without_execution():
    tree, _ = parse_source("def find_max(nums):\n    return nums[0]\n")
    assert infer_example_input(tree) == {"nums": [4, 1, 7]}
    unknown_tree, _ = parse_source("def transform(payload):\n    return payload\n")
    assert infer_example_input(unknown_tree) is None
    sum_tree, _ = parse_source("def sum(a, b, c):\n    return a + b + c")
    assert infer_example_input(sum_tree) == {"a": 5, "b": 10, "c": 15}


def test_example_input_inference_uses_generic_ast_usage_and_type_hints():
    typed_tree, _ = parse_source("def convert(payload: list[int]):\n    return len(payload)")
    assert infer_example_input(typed_tree) == {"payload": [7, 9]}
    structural_tree, _ = parse_source("def first(payload):\n    return payload[0]")
    assert infer_example_input(structural_tree) == {"payload": [4, 1, 7]}
    unknown_tree, _ = parse_source("def transform(payload):\n    return payload")
    assert infer_example_input(unknown_tree) is None


def test_recognized_list_max_pattern_gets_ast_prediction_without_running_source():
    source = "def find_max(nums):\n    if not nums:\n        return None\n    largest = nums[0]\n    for number in nums[1:]:\n        if number > largest:\n            largest = number\n    return largest"
    tree, _ = parse_source(source)
    trace = predict_find_max_trace(tree, source, {"nums": [4, 1, 7]})
    assert trace is not None
    assert trace.trace_kind == "ast_pattern_prediction"
    assert trace.predicted_output == "7"
    assert any(step.event == "Update largest" for step in trace.steps)
    assert predict_find_max_trace(tree, source, {"nums": [True]}) is None


def test_simple_numeric_function_trace_fallback_uses_json_argument_mapping():
    source = "def sum(a, b):\n    return a + b"
    tree, _ = parse_source(source)
    trace = predict_simple_arithmetic_trace(tree, source, {"a": 5, "b": 10})
    assert trace is not None
    assert trace.trace_kind == "ast_pattern_prediction"
    assert trace.status == "ready"
    assert trace.predicted_output == "15"
    assert trace.input_data == {"a": 5, "b": 10}
    assert len(trace.steps) == 2
    assert "a + b" in trace.steps[1].explanation


def test_three_argument_sum_gets_ast_prediction():
    source = "def sum(a, b, c):\n    return a + b + c"
    tree, _ = parse_source(source)
    trace = predict_simple_arithmetic_trace(tree, source, {"a": 10, "b": 5, "c": 15})
    assert trace is not None
    assert trace.status == "ready"
    assert trace.trace_kind == "ast_pattern_prediction"
    assert trace.predicted_output == "30"
    assert len(trace.steps) == 2
    assert "a=10" in trace.steps[0].event
    assert "b=5" in trace.steps[0].event
    assert "c=15" in trace.steps[0].event


def test_arithmetic_fallback_does_not_accept_unsupported_expression_shape():
    source = "def sum(a, b):\n    return helper(a) + b"
    tree, _ = parse_source(source)
    assert predict_simple_arithmetic_trace(tree, source, {"a": 5, "b": 10}) is None


def test_contract_rejects_blank_and_malformed_content():
    with pytest.raises(ValueError):
        ExplanationResponse.model_validate({"title": "Bad", "blocks": [{"type": "bullet_list", "items": [""]}]})
    with pytest.raises(ValueError):
        ExplanationResponse.model_validate({"title": "Bad", "blocks": [{"type": "table", "headers": ["a", "b"], "rows": [["only one"]]}]})


def test_trace_contract_requires_steps_for_ready():
    result = TraceResponse.model_validate({"status": "ready", "confidence": "high", "steps": []})
    assert result.status == "limited"
    assert result.steps == []
    assert result.limitation_message
    missing_note = TraceResponse.model_validate({"status": "needs_input", "confidence": "low", "steps": []})
    assert missing_note.status == "needs_input"
    assert missing_note.limitation_message


def test_source_line_walkthrough_requires_each_noncomment_line():
    from app.analysis import line_by_line_table, parse_source
    source = "# note\nvalue = 1\n\nprint(value)"
    tree, _ = parse_source(source)
    table = line_by_line_table(source, tree)
    assert table is not None
    assert table.headers == ["Line", "Code", "What this line means"]
    assert [row[0] for row in table.rows] == ["2", "4"]
    assert "assigns" in table.rows[0][2]
    assert "Calls `print`" in table.rows[1][2]


def test_syntax_submission_is_saved_and_source_is_preserved(local_database):
    from app.models import SnippetCreate
    original = "if True\n    print('unchanged')"
    response = api.create_snippet(SnippetCreate(source_code=original))
    assert response["response_type"] == "syntax_error"
    saved = database.get_record(response["snippet_id"])
    assert saved["snippet"]["source_code"] == original
    assert saved["explanation"]["response_type"] == "syntax_error"


def test_empty_input_is_rejected_before_model_call():
    from fastapi import HTTPException
    from app.models import SnippetCreate
    with pytest.raises(HTTPException) as raised:
        api.create_snippet(SnippetCreate(source_code="  "))
    assert raised.value.status_code == 422


def test_history_deletion_requires_confirmation_and_cascades(local_database):
    from fastapi import HTTPException
    from app.models import DeleteAllConfirmation, SnippetCreate
    created = api.create_snippet(SnippetCreate(source_code="if True\n    pass"))
    snippet_id = created["snippet_id"]
    with pytest.raises(HTTPException) as raised:
        api.delete_history(DeleteAllConfirmation(confirmed=False))
    assert raised.value.status_code == 400
    assert api.delete_snippet(snippet_id).status_code == 204
    assert database.get_record(snippet_id) is None


def test_model_output_execution_primitives_are_not_used():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "app"
    sources = [path.read_text(encoding="utf-8") for path in root.glob("*.py")]
    trees = [ast.parse(source) for source in sources]
    forbidden_calls = {"eval", "exec", "compile"}
    assert not any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in forbidden_calls
        for tree in trees for node in ast.walk(tree)
    )
    assert not any(token in source for source in sources for token in ("subprocess.", "os.system("))


def test_ollama_rejects_non_loopback_endpoints(monkeypatch):
    monkeypatch.setattr(ollama, "OLLAMA_URL", "http://example.com:11434")
    service, model, detail = ollama.readiness()
    assert not service and not model
    assert "loopback" in detail


def test_valid_explanation_and_complexity_are_saved(local_database, monkeypatch):
    from app.models import SnippetCreate
    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Assignment", blocks=[
                {"type": "paragraph", "content": "The code stores a value."},
                {"type": "numbered_list", "items": ["Line 1 — Store the number in value."]},
            ])
        return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")

    monkeypatch.setattr(api, "generate", fake_generate)
    result = api.create_snippet(SnippetCreate(source_code="value = 1"))
    assert result["complexity"] == {"time": "O(1)", "space": "O(1)"}
    assert database.get_record(result["snippet_id"])["explanation"]["response_type"] == "initial_explanation"


def test_missing_overview_gets_one_corrective_explanation_attempt(local_database, monkeypatch):
    from app.models import SnippetCreate
    calls = {"explanation": 0}

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            calls["explanation"] += 1
            blocks = ([{"type": "heading", "content": "Details"}] if calls["explanation"] == 1 else
                      [{"type": "paragraph", "content": "The code stores a value."},
                       {"type": "numbered_list", "items": ["Line 1 — Store one in value."]}])
            return ExplanationResponse(title="Assignment", blocks=blocks)
        return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")

    monkeypatch.setattr(api, "generate", fake_generate)
    result = api.create_snippet(SnippetCreate(source_code="value = 1"))
    assert result["response_type"] == "initial_explanation"
    assert calls["explanation"] == 2


def test_missing_model_overview_uses_conservative_ast_summary(local_database, monkeypatch):
    from app.models import SnippetCreate
    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Assignment", blocks=[{"type": "heading", "content": "Details"}])
        return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")

    monkeypatch.setattr(api, "generate", fake_generate)
    result = api.create_snippet(SnippetCreate(source_code="value = 1\nprint(value)"))
    assert result["result"]["blocks"][0]["type"] == "paragraph"
    assert "assigns or updates `value`" in result["result"]["blocks"][0]["content"]
    table = next(block for block in result["result"]["blocks"] if block["type"] == "table")
    assert len(table["rows"]) == 2


def test_invalid_agent_one_output_falls_back_to_valid_ast_analysis(local_database, monkeypatch):
    from app.models import SnippetCreate
    from app.ollama import ModelUnavailable

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            raise ModelUnavailable("invalid local analysis response")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Assignment", blocks=[{"type": "paragraph", "content": "This snippet stores one value."}])
        return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")

    monkeypatch.setattr(api, "generate", fake_generate)
    result = api.create_snippet(SnippetCreate(source_code="value = 1"))
    assert result["response_type"] == "initial_explanation"
    assert result["analysis"]["status"] == "valid"
    assert result["analysis"]["variables"][0]["name"] == "value"


def test_simpler_and_trace_interactions_are_saved_and_reused(local_database, monkeypatch):
    from app.models import SnippetCreate, TraceRequest
    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Simple", blocks=[
                {"type": "paragraph", "content": "It saves one value."},
                {"type": "numbered_list", "items": ["Line 1 — Save two in value."]},
            ])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")
        return TraceResponse(status="ready", confidence="medium", input_data=[2], steps=[{"step_number": 1, "event": "Set value", "explanation": "A value is assigned."}])

    monkeypatch.setattr(api, "generate", fake_generate)
    item = api.create_snippet(SnippetCreate(source_code="value = 2"))
    first = api.simpler(item["snippet_id"])
    second = api.simpler(item["snippet_id"])
    assert first["interaction_id"] == second["interaction_id"]
    trace = api.trace(item["snippet_id"], TraceRequest(has_input=False))
    saved = database.get_record(item["snippet_id"])
    assert trace["result"]["trace_kind"] == "ai_prediction"
    assert [row["interaction_type"] for row in saved["interactions"]] == ["simpler_explanation", "trace"]


def test_trace_prompt_receives_an_inferred_editable_function_input(local_database, monkeypatch):
    from app.models import SnippetCreate, TraceRequest
    prompts = []

    def fake_generate(prompt, schema, system, max_tokens=900):
        prompts.append(prompt)
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Find max", blocks=[{"type": "paragraph", "content": "The function finds a large value."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="Approx. O(n)", space="O(1)", time_confidence="medium", space_confidence="high")
        return TraceResponse(status="ready", confidence="medium", input_data=None, steps=[
            {"step_number": 1, "event": "Set largest", "explanation": "Start with the first list item."}
        ])

    monkeypatch.setattr(api, "generate", fake_generate)
    created = api.create_snippet(SnippetCreate(source_code="def find_max(nums):\n    return nums[0]\n"))
    trace = api.trace(created["snippet_id"], TraceRequest(has_input=False))
    assert '"nums": [4, 1, 7]' in prompts[-1]
    assert trace["result"]["input_data"] == {"nums": [4, 1, 7]}


def test_empty_trace_input_uses_inferred_numeric_arguments_not_model_metadata(local_database, monkeypatch):
    from app.models import SnippetCreate, TraceRequest

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Sum", blocks=[{"type": "paragraph", "content": "Adds three values."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")
        return TraceResponse(status="needs_input", confidence="low", input_data={
            "source": {"code": "wrong"}, "selected_json": {"schema": {"type": "table"}}
        }, limitation_message="Insufficient data.")

    monkeypatch.setattr(api, "generate", fake_generate)
    created = api.create_snippet(SnippetCreate(source_code="def sum(a,b,c):\n    return a+b+c"))
    result = api.trace(created["snippet_id"], TraceRequest(has_input=False))["result"]
    assert result["status"] == "ready"
    assert result["trace_kind"] == "ast_pattern_prediction"
    assert result["input_data"] == {"a": 5, "b": 10, "c": 15}
    assert result["predicted_output"] == "30"


def test_trace_retries_limited_response_when_example_data_is_available(local_database, monkeypatch):
    from app.models import SnippetCreate, TraceRequest
    trace_calls = 0

    def fake_generate(prompt, schema, system, max_tokens=900):
        nonlocal trace_calls
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Find max", blocks=[{"type": "paragraph", "content": "The function selects a list value."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="Approx. O(n)", space="O(1)", time_confidence="medium", space_confidence="high")
        trace_calls += 1
        if trace_calls == 1:
            return TraceResponse(status="limited", confidence="low", limitation_message="The model did not use the supplied input.")
        return TraceResponse(status="ready", confidence="medium", steps=[
            {"step_number": 1, "event": "Read first list value", "line_number": 2, "explanation": "The first item initializes the largest value."}
        ])

    monkeypatch.setattr(api, "generate", fake_generate)
    created = api.create_snippet(SnippetCreate(source_code="def find_max(nums):\n    return nums[0]\n"))
    result = api.trace(created["snippet_id"], TraceRequest(has_input=False))["result"]
    assert trace_calls == 2
    assert result["status"] == "ready"
    assert result["input_data"] == {"nums": [4, 1, 7]}


@pytest.mark.parametrize(
    ("source", "expected_input", "expected_output"),
    [
        ("def multiply(a, b):\n    return a * b", {"a": 5, "b": 10}, "50"),
        ("def sum(a, b, c):\n    return a + b + c", {"a": 5, "b": 10, "c": 15}, "30"),
        (
            "def find_max(nums):\n    if not nums:\n        return None\n    largest = nums[0]\n    for number in nums[1:]:\n        if number > largest:\n            largest = number\n    return largest",
            {"nums": [4, 1, 7]},
            "7",
        ),
    ],
)
def test_blank_input_examples_and_max_trace_use_trusted_data_through_http_api(
    local_database, monkeypatch, source, expected_input, expected_output
):
    """Blank-input numeric/list examples stay app-derived despite hostile model metadata."""
    poison = {"source": {"code": "model metadata must not become input"}, "selected_json": {"schema": "not input"}}

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Example", blocks=[{"type": "paragraph", "content": "A sample function."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="O(n)", space="O(1)", time_confidence="high", space_confidence="high")
        return TraceResponse(status="needs_input", confidence="low", input_data=poison,
                             limitation_message="The fake model requests input to exercise the app fallback.")

    monkeypatch.setattr(api, "generate", fake_generate)
    client = TestClient(app)
    created = client.post("/api/snippets", json={"source_code": source})
    assert created.status_code == 200
    snippet_id = created.json()["snippet_id"]
    response = client.post(f"/api/snippets/{snippet_id}/traces", json={"has_input": False, "input_data": None})
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["status"] == "ready"
    assert result["input_data"] == expected_input
    assert result["predicted_output"] == expected_output
    saved = database.get_record(snippet_id)["interactions"][-1]
    assert saved["input_json"] == expected_input
    assert saved["response_json"]["input_data"] == expected_input
    assert saved["input_json"] != poison


def test_user_input_is_the_only_displayed_and_saved_input_when_model_returns_metadata(local_database, monkeypatch):
    from app.models import SnippetCreate, TraceRequest

    poison = {"source": {"code": "wrong"}, "selected_json": {"schema": "wrong"}}

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Transform", blocks=[{"type": "paragraph", "content": "Uses supplied data."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")
        return TraceResponse(status="ready", confidence="low", input_data=poison,
                             steps=[{"step_number": 1, "event": "Read input", "explanation": "Use the supplied payload."}])

    monkeypatch.setattr(api, "generate", fake_generate)
    created = api.create_snippet(SnippetCreate(source_code="def transform(payload):\n    return payload"))
    user_input = {"payload": {"source": "user value", "selected_json": [1, 2]}}
    response = TestClient(app).post(
        f"/api/snippets/{created['snippet_id']}/traces",
        json={"has_input": True, "input_data": user_input},
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["input_data"] == user_input
    assert result["trace_kind"] == "ai_prediction"
    saved = database.get_record(created["snippet_id"])["interactions"][-1]
    assert saved["input_json"] == user_input
    assert saved["response_json"]["input_data"] == user_input


def test_unknown_required_arguments_are_requested_instead_of_taken_from_model_metadata(local_database, monkeypatch):
    from app.models import SnippetCreate

    trace_calls = []

    def fake_generate(prompt, schema, system, max_tokens=900):
        if schema is CodeAnalysis:
            return CodeAnalysis(status="valid")
        if schema is ExplanationResponse:
            return ExplanationResponse(title="Transform", blocks=[{"type": "paragraph", "content": "Uses a payload."}])
        if schema is ComplexityEstimate:
            return ComplexityEstimate(time="O(1)", space="O(1)", time_confidence="high", space_confidence="high")
        trace_calls.append(prompt)
        return TraceResponse(status="ready", confidence="low", input_data={"source": "untrusted"},
                             steps=[{"step_number": 1, "event": "Invented input", "explanation": "Not grounded."}])

    monkeypatch.setattr(api, "generate", fake_generate)
    created = api.create_snippet(SnippetCreate(source_code="def transform(payload):\n    return payload"))
    response = TestClient(app).post(
        f"/api/snippets/{created['snippet_id']}/traces",
        json={"has_input": False, "input_data": None},
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["status"] == "needs_input"
    assert "payload" in result["limitation_message"]
    assert result["input_data"] is None
    assert trace_calls == []
    saved = database.get_record(created["snippet_id"])["interactions"][-1]
    assert saved["input_json"] is None
    assert saved["response_json"]["input_data"] is None

