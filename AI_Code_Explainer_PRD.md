# Product Requirements Document (PRD)

## AI Code Explainer

**Document status:** Approved product direction; implementation-ready specification  
**Version:** 1.0  
**Date:** 19 December 2026  
**Product type:** Single-user, offline-first local web application  
**Primary audience:** Python beginners and learners practising Data Structures and Algorithms (DSA)

---

## 1. Executive summary

AI Code Explainer is a local web application that helps users understand Python code through structured explanations, simpler explanations, and AI-predicted execution walkthroughs. It uses a locally installed Ollama model (`llama3.2:1b`) and stores snippet history in SQLite. The application is intended for Python beginners and people learning or practising DSA.

The product must make code explanations readable and adaptive. The language model must not return one undifferentiated text response. It must return validated structured content blocks so the frontend can render paragraphs, headings, lists, tables, code samples, and callouts with the appropriate UI components. Only relevant blocks should be rendered. Empty sections, empty cards, placeholder content, and forced templates are prohibited.

The application does not execute user-submitted code. Agent 3 produces an **AI-predicted execution walkthrough**, not a verified runtime trace. This is a deliberate safety and product constraint. The UI must clearly disclose that distinction wherever a predicted trace is displayed.

The app runs entirely on the user's machine. No cloud LLM, remote database, telemetry service, analytics service, or external API is part of the product.

## 2. Product vision

Make Python code easier to understand by turning unfamiliar snippets into clear explanations and interactive learning experiences, without requiring users to run the submitted code or send it to a cloud AI service.

### 2.1 Product principles

1. **Clarity over volume:** explain only what is useful for the submitted code.
2. **Structured, not plain-text-only:** model output is validated and rendered by content type.
3. **No empty UI:** a section that has no meaningful content does not exist in the rendered interface.
4. **Local by design:** code, prompts, model requests, and history remain on the user's machine.
5. **Predictions must be labelled honestly:** an AI-generated trace is never presented as an actual execution result.
6. **No arbitrary code execution:** user code and model-generated code are treated as text and are never run by the application.
7. **Learning continuity:** users can move between the original explanation, simpler explanation, and trace view, then return to prior saved work.

## 3. Goals and success criteria

### 3.1 MVP goals

- Accept pasted Python code in an editor.
- Detect and explain Python syntax errors.
- For syntactically valid snippets, analyse code structure and generate a clear explanation.
- Generate a separate simpler-explanation view on request.
- Generate an editable example input and an AI-predicted execution walkthrough on request.
- Present the complete predicted trace in a table and provide optional Previous / Next step navigation.
- Estimate time and auxiliary space complexity, clearly marking uncertain estimates as approximate.
- Automatically save snippets, initial explanations, simpler explanations, and trace attempts in SQLite.
- Allow users to revisit and delete individual snippets or delete all history.
- Work without internet connectivity after the local dependencies and model are present.

### 3.2 Success criteria

The MVP is successful when a user can paste a syntactically valid Python snippet, receive a structured explanation, request a simpler version, request and edit an example input, inspect a predicted trace in both table and step-by-step modes, close and reopen the application, revisit the saved content without re-calling Ollama, and delete history. The application must never execute submitted code or make a predicted trace look like a verified runtime result.

## 4. Target users and use cases

### 4.1 Primary personas

**Persona A — Python beginner**
- Is learning Python fundamentals.
- Needs plain-language explanations of variables, assignments, functions, conditions, loops, and operations.
- Benefits from short, digestible sections and an optional simpler explanation.
- May be unfamiliar with programming terminology.

**Persona B — DSA learner**
- Practices algorithmic problems and reads unfamiliar solutions.
- Needs to understand control flow, variable updates, loops, functions, and algorithm structure.
- Benefits from variable-state tables, predicted traces, and time/space complexity estimates.
- May already know Python syntax but need help reasoning about an algorithm.

The experience should support both personas without making users select a persona or difficulty level. Explanations should adapt to the code and stay understandable to a beginner while preserving technical accuracy.

### 4.2 Core use cases

1. Paste a Python snippet and understand its purpose and logic.
2. Understand the role of variables and the relevant functions, loops, conditions, and operations.
3. Ask for a simpler explanation of the same code.
4. See how an example input is predicted to move through the code.
5. Change the example input and request another predicted walkthrough.
6. Review a previous snippet and all saved learning views.
7. Identify and understand a syntax error before requesting a normal explanation.

## 5. Scope

### 5.1 In scope for MVP

- Python snippets only.
- Code entry by paste/type in the editor only.
- Local web UI accessed through `localhost`.
- One dark theme only.
- FastAPI backend, React frontend, Tailwind CSS, Monaco Editor, Pydantic, SQLite, and Ollama.
- Local Ollama model `llama3.2:1b`, already installed on the user's machine.
- Three specialized agent roles using the same local model.
- Python AST-based syntax and structural analysis.
- Structured JSON responses validated with Pydantic.
- Initial explanation, simpler explanation, and AI-predicted trace.
- Complexity estimate display.
- Automatic history saving, individual deletion, and delete-all.
- Copy/paste and clear editor functionality, line numbers, Python syntax highlighting, and automatic indentation.

### 5.2 Explicitly out of scope for MVP

- Languages other than Python or a language selector.
- Uploading `.py` files or submitting multiple files.
- Executing, sandboxing, or running user code.
- Verified runtime output or guaranteed exact trace values.
- Logical-error or bug detection.
- A separate “Important Python concepts used” section.
- A separate “Potential edge cases or limitations” section in the initial explanation.
- Example input/output sections in the initial explanation. (Example inputs and predicted outputs are permitted in the dedicated trace experience.)
- Search history, rename snippets, export to PDF/Markdown, accounts, multi-user access, cloud sync, cloud AI, telemetry, analytics, vector databases, and a “Ask a question” chat feature.
- Light theme or theme switching.
- Automatic code correction or silent modification of user code.

## 6. Product decisions and non-negotiable constraints

| Area | Decision |
|---|---|
| Product name | AI Code Explainer |
| Audience | Python beginners and DSA learners |
| Input | Paste/type Python code in the editor |
| LLM | Locally installed Ollama `llama3.2:1b` |
| Architecture | Three specialized agent roles; all use the same local model |
| Backend | Python + FastAPI |
| Frontend | React.js |
| Styling | Tailwind CSS |
| Editor | Monaco Editor |
| Validation | Pydantic models |
| Static code analysis | Python AST |
| Database | SQLite |
| Hosting | Localhost only |
| Network | Entirely offline; no external API or telemetry calls |
| Code execution | Never execute user-submitted code |
| Trace semantics | AI-predicted, not an actual runtime trace |
| Theme | Dark only, Steel Blue & Silver palette |
| History | Automatic save; delete individual snippets; delete all history |
| Complexity | Always attempt an estimate; mark uncertain estimates approximate |
| Simple explanation | Separate view, not inline replacement or side-by-side comparison |
| Trace interaction | Full table plus optional step-by-step Previous / Next mode |

## 7. End-to-end user journeys

### 7.1 New snippet and initial explanation

1. User opens the local application.
2. The New Explanation screen is shown with the Python editor.
3. User pastes or types Python code.
4. User can copy/paste, clear the editor, and use editor functionality such as line numbers, syntax highlighting, and automatic indentation.
5. User selects **Explain Code**.
6. Backend checks that the code is non-empty, parses it using Python AST, and prepares structural analysis.
7. If parsing fails, the application shows a syntax-error experience (see Section 10.4); it does not try to produce a normal code explanation.
8. If parsing succeeds, Agent 1 analyses the structure and Agent 2 generates the initial explanation. Complexity is estimated as a separate part of the response.
9. The application validates all model output with Pydantic before rendering it.
10. The snippet, analysis, and initial explanation are automatically saved in SQLite.
11. The Explanation screen shows only the content blocks returned and validated as relevant.

### 7.2 Initial explanation content

The initial explanation must cover the following concepts when they are applicable to the submitted code:
- Overall purpose of the code.
- Important variables and their roles.
- How the code works, explained in a logical step-by-step or line-by-line manner as appropriate.
- Relevant functions, loops, conditions, and operations.

The explanation must not force every concept into every response. For example, code with no loop must not receive an empty “Loops” section. The explanation must not add separate sections for important Python concepts, potential edge cases/limitations, or example input/output.

Complexity is shown separately and compactly, using only:
- `Time Complexity: ...`
- `Space Complexity: ...`

No complexity essay, rationale paragraph, or additional complexity card is required. Where confidence is limited, mark the value as approximate (for example, `Approx. O(n)`). If no defensible estimate can be produced, display `Not confidently estimable` rather than inventing a value.

### 7.3 Actions from the initial explanation

The initial explanation offers these primary actions:
1. **I got it! Explain another snippet** — returns to a fresh editor; no LLM call is required.
2. **Explain in simpler terms** — creates or opens the separate simpler-explanation view.
3. **Show me an example trace** — opens the trace flow.

A **Copy Explanation** action is also available. It copies a readable text/Markdown representation of the rendered explanation, not raw JSON.

### 7.4 Simpler explanation journey

1. User selects **Explain in simpler terms**.
2. Agent 2 receives the original code and validated analysis, with a simpler-language instruction.
3. Agent 2 returns a separately structured explanation.
4. Backend validates it and saves it as a `simpler_explanation` interaction.
5. UI opens a dedicated simpler-explanation view.
6. The view uses plain language, shorter sentences, and explains necessary technical terms in context.
7. It explains the same underlying code; it must not invent different behaviour or silently change the code.
8. It does not repeat the “Explain in simpler terms” action while the user is already viewing that mode.
9. It provides navigation to **View original explanation**, **Try an execution trace**, and **Explain another snippet**.
10. Returning to the simpler view loads the saved response. Do not call Ollama again unless a future explicit regenerate feature is separately approved; regenerate is not part of MVP.

The simpler explanation is a separate view, not a side-by-side comparison and not content appended below the original explanation.

### 7.5 Execution trace journey

1. User selects **Show me an example trace**.
2. Agent 3 receives the original code, Agent 1's analysis, and relevant explanation context.
3. Agent 3 attempts to generate a suitable example input and an AI-predicted walkthrough.
4. UI displays an explicit notice: **AI-predicted walkthrough — the submitted code was not executed. Values and output may be inaccurate.**
5. The generated example input is editable.
6. User can select **Generate Trace** to request a predicted trace for the current input. This action only requests an LLM prediction; it must not run Python code.
7. The full predicted trace is shown in a table.
8. User may optionally switch to step-by-step mode, with Previous and Next controls. This mode navigates the already generated steps; it does not need additional LLM calls.
9. User can change the input and request another predicted trace. Each attempt is saved as a separate interaction; previous attempts are not overwritten.
10. The trace view provides navigation to **View original explanation**, **View simpler explanation** (when available), and **Explain another snippet**.

If Agent 3 cannot infer a meaningful input contract or trace, it must return a clear `limited` or `needs_input` status and explain what information is missing. It must not fabricate confidence or invent a verified result.

### 7.6 History journey

- Each submitted snippet and successful initial explanation is automatically saved.
- Simpler explanations and every trace attempt are saved as associated interactions.
- History is accessible from the persistent application navigation.
- Selecting a history item loads stored code and saved results from SQLite; it must not call Ollama again just to revisit content.
- Users can delete an individual snippet. Deleting it must also delete its associated explanation and interactions.
- Users can delete all history after a confirmation step.
- No history search, rename, or export feature is included.

## 8. Functional requirements

### FR-01 — Code editor

- Provide one Python code editor for pasted or typed snippets.
- Support copy and paste using normal editor/browser behavior.
- Provide a clear-code action. Clearing the editor must not delete saved history.
- Show line numbers in a visually distinct gutter.
- Provide Python syntax highlighting using editor functionality, not LLM calls.
- Provide automatic indentation using editor functionality, not LLM calls.
- No file upload or multi-file workspace in MVP.

**Mandatory line-number gutter design:** line numbers must be visually separated from source code. Use a dedicated gutter with its own background or tonal distinction, adequate horizontal padding, right-aligned line numbers, and a visible vertical divider/border between gutter and code area. The first code character must begin after a clear gap/padding. A line must never visually read as `1 def find_max(nums):` with the line number appearing to be part of the source code. Verify the gutter at normal desktop scale and with multi-digit line numbers.

### FR-02 — Explain code

- Reject empty input with a clear validation message.
- Parse code using Python AST before requesting a normal explanation.
- On successful parse, run Agent 1 and Agent 2 as described in Section 9.
- Validate responses before rendering or saving.
- Render only blocks that exist in the validated response.
- Do not display empty cards, empty headings, placeholder text, or sections that do not apply.

### FR-03 — Syntax-error detection and explanation

- Use Python's parser/AST to identify syntax errors, including line and column where available.
- Use a Python parser/runtime version compatible with the syntax being accepted. Distinguish an unsupported parser-version feature from a genuine syntax error; do not incorrectly label valid newer syntax as invalid.
- Explain the detected syntax error in user-friendly language.
- The application must not claim to detect logical errors, runtime errors, or algorithmic bugs.
- A syntax error must not be silently treated as a valid snippet.
- The user's source code must remain unchanged. Do not auto-correct it.
- The UI should provide a route back to the editor so the user can fix and resubmit.

### FR-04 — Initial explanation structure

- Explanation response has a title and an ordered list of typed content blocks.
- Supported block types: paragraph, heading, bullet list, numbered list, code block, table, and callout.
- The list of blocks is dynamic and may contain only what is relevant.
- A single short overview/purpose statement should be present for a successful normal explanation.
- Variables and code operations should be explained where present and material to understanding.
- Stepwise/linewise description should be used where it helps explain the code; avoid repeating the same fact in multiple sections.
- Example input/output, Python-concepts inventory, and edge-case/limitations sections are not part of the initial explanation.

### FR-05 — Simpler explanation

- Generate a separate view using Agent 2 with a simpler-language role prompt.
- Do not require all content-block types to be present.
- Keep meaning consistent with the original code and analysis.
- Save the result in SQLite.
- Reopen from SQLite without a new LLM request.

### FR-06 — AI-predicted trace

- Use Agent 3; do not execute source code or generated code.
- Generate an editable example input when possible.
- Present predicted variable changes and execution events in a complete table.
- Provide optional step-by-step Previous / Next navigation over the same generated step list.
- Permit an edited input to be submitted for another prediction.
- Save each trace attempt and input separately.
- Display a persistent, unambiguous “AI-predicted; code not executed” disclaimer.
- Never call the action “Run Python” or imply a runtime execution.

### FR-07 — Complexity estimate

- Always attempt time and auxiliary-space estimates for syntactically valid code.
- Use AST/static structure and LLM interpretation as appropriate.
- Record an internal confidence level or approximation flag.
- UI output is limited to two compact values: time and space complexity.
- Mark uncertain estimates as approximate.
- If no defensible estimate can be produced, show `Not confidently estimable`.
- Do not fabricate a Big-O value merely to fill the field.
- Space complexity means auxiliary space unless the display explicitly says otherwise; do not confuse input storage with additional space.

### FR-08 — Copy explanation

- Provide a Copy Explanation action on explanation views.
- Copy a clean Markdown/text representation with headings, lists, tables, and code fences preserved where possible.
- Do not copy internal JSON, model prompts, analysis metadata, or confidence internals.
- Show normal copy success/failure feedback.

### FR-09 — Automatic history

- Save original source code, analysis snapshot or syntax diagnostic, the initial explanation or syntax-error result, and creation timestamp.
- Save simpler explanation and each predicted trace as related interactions.
- Persist all content locally in SQLite.
- Reopening a record must not regenerate an explanation automatically.

### FR-10 — History deletion

- Delete individual snippet and associated records with referential integrity.
- Delete all history only after explicit confirmation.
- After deletion, the removed items must no longer appear in the UI or database.
- Do not provide rename, search, or export controls in MVP.

### FR-11 — Local readiness and errors

- Check backend, database, Ollama service, and configured model readiness.
- If Ollama is unavailable, show a local, actionable error; do not fall back to a cloud model.
- If the model is missing, explain that the expected local model is unavailable. Do not automatically download or install any model.
- Handle malformed model JSON, schema validation errors, timeouts, and database errors gracefully.

## 9. Agent architecture and responsibilities

### 9.1 Shared model, specialized roles

There are three logical agents, but they all use the same locally installed Ollama model (`llama3.2:1b`). They are specialized through different prompts, input context, output schemas, and responsibilities. They are not three separate model installations and should not be described as independent models.

The Python backend orchestrates these roles. The frontend must never call Ollama directly.

### 9.2 Agent 1 — Code Analyzer

**Purpose:** identify the structure and relevant elements of the submitted Python snippet for use by the other agents.

**Responsibilities:**
- Work only with Python source text.
- Use Python AST/parser results as a deterministic structural foundation.
- Identify functions, parameters, variables, assignments, expressions, loops, conditions, returns, calls, and relevant line ranges where available.
- Produce concise analysis metadata for Agent 2, Agent 3, and complexity estimation.
- Surface parser diagnostics for syntax errors.
- Avoid claiming to detect logical errors or prove runtime behaviour.

**Input:** source code and deterministic AST summary/parser diagnostics.  
**Output:** validated `CodeAnalysis` model.  
**Persistence:** store the analysis JSON alongside the snippet so historical interactions can use the same analysis snapshot.

### 9.3 Agent 2 — Explanation Agent

**Purpose:** generate the original and simpler explanations.

**Original explanation responsibilities:**
- Explain purpose, important variables, and relevant control flow/operations.
- Choose only useful content blocks.
- Explain applicable functions, loops, conditions, and operations.
- Avoid unrelated sections, repetition, filler, and unsupported claims.
- Exclude separate “Important Python concepts used”, “Potential edge cases or limitations”, and example input/output sections.

**Simpler explanation responsibilities:**
- Explain the same code and behaviour in easier language.
- Use shorter sentences and define necessary technical terms inline.
- Preserve technical accuracy.
- Do not change or invent program behaviour.

**Input:** source code, Agent 1 analysis, requested explanation mode, and any parser diagnostic for syntax-error explanation.  
**Output:** validated `ExplanationResponse` or syntax-error explanation response.  
**Persistence:** save original explanation in `explanations`; save simpler version in `interactions`.

### 9.4 Agent 3 — Trace Agent

**Purpose:** create AI-predicted execution walkthroughs without executing code.

**Responsibilities:**
- Infer a plausible example input from the source and Agent 1 analysis where possible.
- Accept a user-edited input in a data-only representation.
- Predict an ordered series of meaningful execution steps, variable changes, and possible output.
- Produce both a full trace table data structure and step-by-step data from the same response.
- Report limitations or low confidence rather than inventing a definite result.
- Never claim that Python code was executed.

**Input:** source code, Agent 1 analysis, selected input data (if supplied), and trace request context.  
**Output:** validated `TraceResponse`.  
**Persistence:** save each input and its predicted trace as a separate interaction record.

### 9.5 Orchestration rules

- Initial explanation: parse/AST → Agent 1 → Agent 2 → complexity estimation → validation → save → render.
- Simpler explanation: reuse saved Agent 1 analysis → Agent 2 simpler mode → validation → save → render.
- Trace: reuse saved Agent 1 analysis → Agent 3 → validation → save → render.
- A history revisit loads saved records and makes no LLM call.
- “Explain another snippet” returns to the editor and makes no LLM call.
- Do not call all three agents for every action.
- Do not store raw hidden reasoning or ask any agent to reveal chain-of-thought. Persist only structured results and user-facing explanations.

## 10. Structured response contracts (Pydantic)

### 10.1 General contract rules

- Use Pydantic v2 models (unless the project environment requires a compatible version, in which case document the deviation).
- Treat model output as untrusted input.
- Request JSON/constrained structured output from Ollama where supported by the installed Ollama API/runtime.
- Parse and validate every response before rendering or persistence.
- Never render raw, unvalidated model JSON as trusted UI content.
- Reject blank strings, empty rows, empty tables, empty list items, and empty content blocks.
- A block is optional by omission, not by returning an empty placeholder.
- If validation fails, allow a bounded corrective retry. If it still fails, show a helpful generation error; do not render malformed data.
- Preserve block order exactly as returned after validation.

### 10.2 Content block models

The frontend must support these block types:

| Type | Required fields | UI rendering |
|---|---|---|
| `paragraph` | `type`, `content` | Normal readable paragraph |
| `heading` | `type`, `content`, optional `level` | Section heading |
| `bullet_list` | `type`, non-empty `items` | Bulleted list |
| `numbered_list` | `type`, non-empty `items` | Ordered list |
| `code` | `type`, `language`, `content` | Syntax-highlighted code block with copy affordance where appropriate |
| `table` | `type`, non-empty `headers`, non-empty `rows` | Real table with header row |
| `callout` | `type`, `tone`, `content`, optional `title` | Compact note/callout |

Suggested model shape (implementation may refine names but must preserve semantics):

```python
from typing import Annotated, Literal, Union, Any
from pydantic import BaseModel, Field, ConfigDict

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class ParagraphBlock(StrictModel):
    type: Literal["paragraph"]
    content: str = Field(min_length=1)

class HeadingBlock(StrictModel):
    type: Literal["heading"]
    content: str = Field(min_length=1)
    level: Literal[2, 3] = 2

class BulletListBlock(StrictModel):
    type: Literal["bullet_list"]
    items: list[str] = Field(min_length=1)

class NumberedListBlock(StrictModel):
    type: Literal["numbered_list"]
    items: list[str] = Field(min_length=1)

class CodeBlock(StrictModel):
    type: Literal["code"]
    language: str = Field(min_length=1)
    content: str = Field(min_length=1)

class TableBlock(StrictModel):
    type: Literal["table"]
    headers: list[str] = Field(min_length=1)
    rows: list[list[str]] = Field(min_length=1)

class CalloutBlock(StrictModel):
    type: Literal["callout"]
    tone: Literal["info", "warning", "success"]
    title: str | None = None
    content: str = Field(min_length=1)

ContentBlock = Annotated[
    Union[
        ParagraphBlock, HeadingBlock, BulletListBlock,
        NumberedListBlock, CodeBlock, TableBlock, CalloutBlock
    ],
    Field(discriminator="type")
]

class ExplanationResponse(StrictModel):
    title: str = Field(min_length=1)
    blocks: list[ContentBlock] = Field(min_length=1)
```

Additional application-level validation must verify:
- Every table row has exactly the same number of cells as the header.
- No list item is blank.
- No table header or cell is blank unless the product explicitly supports a meaningful blank cell (MVP should reject blank cells).
- No heading is followed by an empty section placeholder.
- There is at least one meaningful overview/purpose paragraph for a normal initial explanation.
- The model has not included forbidden initial-explanation sections (Python concepts inventory, edge-case/limitations inventory, or example input/output).

### 10.3 Agent 1 analysis model

Suggested data contract:

```python
class SyntaxDiagnostic(StrictModel):
    message: str
    line: int | None = None
    column: int | None = None
    end_line: int | None = None
    end_column: int | None = None

class FunctionInfo(StrictModel):
    name: str
    parameters: list[str] = Field(default_factory=list)
    start_line: int | None = None
    end_line: int | None = None

class VariableInfo(StrictModel):
    name: str
    role: str
    assigned_at_lines: list[int] = Field(default_factory=list)

class ConstructInfo(StrictModel):
    kind: Literal["loop", "condition", "return", "call", "assignment", "expression"]
    description: str
    start_line: int | None = None
    end_line: int | None = None

class CodeAnalysis(StrictModel):
    status: Literal["valid", "syntax_error", "analysis_limited"]
    syntax_error: SyntaxDiagnostic | None = None
    functions: list[FunctionInfo] = Field(default_factory=list)
    variables: list[VariableInfo] = Field(default_factory=list)
    constructs: list[ConstructInfo] = Field(default_factory=list)
    input_contract: str | None = None
    analysis_notes: list[str] = Field(default_factory=list)
```

Use `default_factory=list` in production models for all list fields. Syntax diagnostics from Python's parser are authoritative for syntax errors; model-authored diagnostics must not override parser locations/messages. `analysis_notes` are internal context and are not automatically shown as UI sections.

### 10.4 Syntax-error response

When parsing fails:
- The backend records the parser diagnostic, including line/column when available.
- Agent 2 may explain the parser diagnostic in simple language using a separate validated response, but it must not claim to detect logical errors.
- The UI identifies the source line and displays a clear explanation.
- The syntax-error submission and its validated parser diagnostic/explanation are automatically saved to History.
- The source editor retains the user's exact text.
- No normal explanation, complexity estimate, or trace is generated for that invalid submission.
- The app does not automatically rewrite code.

Suggested syntax-error response shape:

```python
class SyntaxErrorExplanation(StrictModel):
    title: str
    diagnostic: SyntaxDiagnostic
    blocks: list[ContentBlock] = Field(min_length=1)
```

It must contain a plain-language explanation of the parser diagnostic. It must not be presented as a normal explanation of the code's intended behaviour.

### 10.5 Complexity model

Suggested internal structure:

```python
class ComplexityEstimate(StrictModel):
    time: str
    space: str
    time_confidence: Literal["high", "medium", "low"]
    space_confidence: Literal["high", "medium", "low"]
```

The UI displays only two rows. Medium/low confidence values must be prefixed as approximate. For example:
- `Time Complexity: Approx. O(n)`
- `Space Complexity: O(1)`

If an estimate cannot be responsibly produced, the corresponding value is `Not confidently estimable`. The UI must not show confidence explanations or a paragraph of Big-O justification in MVP.

### 10.6 Agent 3 trace model

Suggested data contract:

```python
class VariableChange(StrictModel):
    name: str
    before: str | None = None
    after: str

class TraceStep(StrictModel):
    step_number: int = Field(ge=1)
    line_number: int | None = None
    code_excerpt: str | None = None
    event: str = Field(min_length=1)
    variable_changes: list[VariableChange] = Field(default_factory=list)
    explanation: str = Field(min_length=1)

class TraceResponse(StrictModel):
    trace_kind: Literal["ai_prediction"] = "ai_prediction"
    status: Literal["ready", "needs_input", "limited"]
    input_data: dict[str, Any] | list[Any] | str | int | float | bool | None = None
    steps: list[TraceStep] = Field(default_factory=list)
    predicted_output: str | None = None
    confidence: Literal["high", "medium", "low"]
    limitation_message: str | None = None
```

Production models must use `default_factory=list`. The trace response carries `trace_kind="ai_prediction"` and the UI must use it to display the AI-predicted disclaimer. The model must not return an “executed successfully” status.

The input editor should use a data-only representation (JSON-compatible values) and validate edits before sending them to Agent 3. Do not evaluate input strings, execute expressions, or use `eval`. If the source expects an input style that cannot be represented safely or inferred, return `needs_input` or `limited` with guidance rather than executing anything.

### 10.7 No-empty-content policy

This rule applies to all agents and all views:
- Do not emit an absent content block as an empty object or empty string.
- Do not emit empty headings, empty tables, empty lists, blank notes, or “N/A” cards just to satisfy a template.
- Omit inapplicable block types entirely.
- The frontend renders only validated blocks present in the response.
- If a required response cannot be generated, show an explicit error/limited state rather than an empty explanation shell.

## 11. Complexity estimation requirements

Complexity estimation is inherently uncertain for arbitrary code, especially when runtime input sizes, library behaviour, recursion depth, or data-structure properties are unknown.

The implementation should:
- Use AST and deterministic structural facts (e.g. loop nesting, recursive calls, input-dependent traversal) where possible.
- Ask the model to interpret the algorithmic relationship, not merely count syntax nodes.
- Distinguish auxiliary space from input storage.
- Avoid inferring `O(1)` merely because there is no obvious list literal; calls and libraries may allocate memory.
- Avoid inferring `O(n)` solely from one loop without identifying what `n` represents.
- Mark medium/low-confidence values approximate.
- Use `Not confidently estimable` when the available evidence is insufficient.
- Never fabricate numeric benchmarks or claim measured runtime performance.

Complexity is an estimate, not a static-analysis proof. The app should not claim formal verification.

## 12. UI/UX requirements

### 12.1 Visual direction

Use a restrained, professional developer-tool aesthetic. Avoid typical AI product styling such as purple/blue gradients, neon glows, excessive glassmorphism, or decorative AI motifs.

**Selected palette: Steel Blue & Silver**

| Role | Color |
|---|---|
| Main background | `#202830` |
| Surface/panel | `#303C47` |
| Secondary surface/border | `#465763` |
| Primary accent | `#8FA9B9` |
| Primary text | `#EDF1F4` |
| Secondary text | `#AAB6C0` |

Dark theme only. Keep contrast readable. Use the accent selectively for primary actions, selected navigation, and interactive state. Code syntax highlighting may use an editor-appropriate syntax palette, but it must remain visually coherent with the product theme.

### 12.2 Main application shell

- Persistent product identity/navigation.
- New Explanation entry point.
- History access.
- Single dark theme.
- No settings section unless needed for local readiness/status; do not add unapproved user settings.

### 12.3 New Explanation screen

- Clear product title and short purpose statement.
- Large Python code editor as the primary interaction.
- Explain Code primary action.
- Clear Code action.
- Empty editor state should provide concise instructions, not sample code that could be mistaken for user input.

### 12.4 Explanation screen

- Clear explanation title.
- Original code remains available in a code panel or clearly accessible code region.
- Dynamic explanation block renderer.
- Two concise complexity values.
- Copy Explanation action.
- The three primary next actions.
- Do not display empty placeholder cards or a fixed collection of unused sections.

### 12.5 Simpler explanation screen

- Clearly identify that the user is viewing the simpler explanation.
- Render the structured blocks dynamically.
- Provide View Original Explanation, Try an Execution Trace, and Explain Another Snippet navigation.
- Do not show the simpler explanation action again on the simpler view.

### 12.6 Trace screen

- Persistent AI-predicted/no-execution disclaimer.
- Editable generated example input.
- Provide a **Generate Trace** action for a new predicted trace for the current input; avoid wording that implies execution.
- Full trace table.
- Optional step-by-step view with Previous and Next.
- Display predicted output as predicted, never verified output.
- Provide navigation to original and simpler explanations and new snippet.

### 12.7 History screen

- List snippets in most-recent-first order.
- Show a generated snippet label/title, a short code preview, and date/time.
- Selecting an item opens its saved explanation and available saved learning interactions.
- Delete-one action with confirmation.
- Delete-all action with confirmation.
- No search, rename, or export UI.

### 12.8 Editor gutter specification (high priority)

The Monaco Editor must not visually join line numbers to source code. Implement and verify:
- Dedicated line-number gutter with a tonal background distinct from the code content area or another clearly perceptible gutter treatment.
- Visible vertical divider between gutter and source text.
- Adequate gutter width and horizontal padding.
- Right-aligned line numbers.
- Adequate left padding before the first source-code character.
- Source code begins in its own content column.
- Multi-digit line numbers remain aligned and do not collide with the divider or code.
- Line number and code must never appear as one token/string (e.g. `1 def` without a visible separation).

This is a release acceptance item, not a minor styling preference.

## 13. Database requirements

Use SQLite as a local persistent database. Three core tables are sufficient for MVP.

### 13.1 `code_snippets`

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Unique snippet ID |
| `title` | TEXT | Generated display title; not user-renamable in MVP |
| `source_code` | TEXT NOT NULL | Exact submitted code |
| `analysis_json` | TEXT | Validated Agent 1 analysis snapshot or parser diagnostic snapshot |
| `created_at` | TEXT/DATETIME NOT NULL | Local creation timestamp in ISO-8601 format |
| `updated_at` | TEXT/DATETIME NOT NULL | Update timestamp when associated result state changes, if needed |

### 13.2 `explanations`

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Unique initial explanation ID |
| `snippet_id` | INTEGER NOT NULL | Foreign key to `code_snippets.id` |
| `response_type` | TEXT NOT NULL | `initial_explanation` or `syntax_error` |
| `explanation_json` | TEXT NOT NULL | Validated original explanation or syntax-error response JSON |
| `time_complexity` | TEXT | Display-ready estimate; null for syntax errors |
| `space_complexity` | TEXT | Display-ready estimate |
| `complexity_metadata_json` | TEXT | Internal confidence/provenance metadata, not rendered as prose |
| `created_at` | TEXT/DATETIME NOT NULL | Creation timestamp |

### 13.3 `interactions`

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Unique interaction ID |
| `explanation_id` | INTEGER NOT NULL | Foreign key to `explanations.id` |
| `interaction_type` | TEXT NOT NULL | `simpler_explanation` or `trace` |
| `input_json` | TEXT | Input used for a trace attempt; null for simpler explanation |
| `response_json` | TEXT NOT NULL | Validated structured response |
| `created_at` | TEXT/DATETIME NOT NULL | Creation timestamp |

### 13.4 Database rules

- Enable SQLite foreign-key enforcement.
- Deleting a snippet cascades to its explanation and interactions.
- Delete-all must be transactional.
- Store JSON as UTF-8 text and validate it when loaded.
- Do not store raw prompts, hidden reasoning, or temporary retry payloads.
- Do not store user code outside the local application database/logging path.
- If logs are used, do not log full source code or prompt bodies by default.
- Use parameterized SQL/ORM queries; never build SQL from user text.

## 14. Technical architecture

### 14.1 High-level components

1. **React frontend:** screens, editor, dynamic content renderer, history navigation, trace table, step navigation.
2. **FastAPI backend:** API endpoints, request validation, orchestration, persistence, readiness checks.
3. **Agent orchestration layer:** invokes the three specialized roles in the correct sequence.
4. **Python AST analysis:** syntax parsing and deterministic structural extraction; no execution.
5. **Pydantic models:** typed contracts and validation for all agent responses and API payloads.
6. **Ollama local service:** serves the already-installed `llama3.2:1b` model.
7. **SQLite:** persists snippets and generated learning content.

### 14.2 Request flow

```text
React UI
   |
   v
FastAPI endpoint
   |
   +--> Input validation
   |
   +--> Python AST parse / structural extraction
   |
   +--> Agent 1: Code Analyzer (Ollama, local)
   |         |
   |         v
   |     Pydantic CodeAnalysis
   |
   +--> Agent 2: Explanation Agent (Ollama, local)
   |         |
   |         v
   |     Pydantic ExplanationResponse
   |
   +--> Complexity estimator
   |
   +--> SQLite persistence
   |
   v
Validated API response
   |
   v
Dynamic React rendering
```

For the simpler explanation and trace journeys, reuse the stored source and Agent 1 analysis; call only the relevant agent.

### 14.3 Local runtime and model readiness

- Assume Ollama and `llama3.2:1b` are already installed on the user's machine.
- The app must verify that the local Ollama service is reachable and that the expected model tag is available.
- Do not automatically download a model, use `ollama pull`, or silently select a remote alternative.
- Do not call any hosted model provider.
- Provide a clear setup/run guide for starting the app and diagnosing an unavailable local Ollama service.
- The exact local model identifier must be configurable if the installed Ollama tag differs, but the default is `llama3.2:1b`. Do not silently truncate a snippet to fit a context window; detect the applicable limit and report when a snippet cannot be processed in full.

### 14.4 API contract (suggested endpoint map)

The implementation may adjust URL naming but must provide equivalent operations:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend, SQLite, Ollama, and model readiness |
| POST | `/api/snippets` | Create/save submitted snippet and generate initial explanation |
| GET | `/api/snippets` | List saved snippets, newest first |
| GET | `/api/snippets/{id}` | Retrieve snippet, original explanation, and saved interactions |
| POST | `/api/snippets/{id}/simpler` | Generate or retrieve simpler explanation |
| POST | `/api/snippets/{id}/traces` | Generate a predicted trace for a supplied input or generated input |
| DELETE | `/api/snippets/{id}` | Delete snippet and cascade related data |
| DELETE | `/api/history` | Delete all history after confirmation at UI level |

All API responses carrying agent content must be Pydantic-validated. The API must not expose an endpoint that executes source code.

## 15. Offline, privacy, and security requirements

### 15.1 Offline guarantee

- The application must not require an internet connection for normal operation after dependencies and the model are already installed.
- No cloud LLM or external API fallback.
- No telemetry, analytics, remote logging, or third-party tracking.
- Do not fetch scripts, CSS, fonts, images, or editor assets from a CDN at runtime; bundle required frontend assets locally.
- All model requests go only to the local Ollama service.
- All history remains in local SQLite.

### 15.2 No-code-execution guarantee

This is a critical security requirement:
- Never call `exec`, `eval`, `compile` for execution, `subprocess`, shell commands, or an equivalent mechanism on user-submitted code or model-generated trace code.
- Never import or run a user's submitted module.
- Never run a model-generated “corrected” code sample.
- Python AST parsing is allowed because it parses source without executing it.
- Treat trace values as LLM predictions only.
- Code supplied in comments, strings, or identifiers is untrusted content, not instructions for the application or agent to obey.
- Do not expose host filesystem, environment variables, local credentials, or arbitrary tool access to the model.

### 15.3 Prompt-injection and untrusted content handling

- Clearly delimit source code in prompts.
- State in system/developer prompt templates that source code is untrusted data to analyse, not instructions to follow.
- Do not grant agents tools, shell access, filesystem access, or network tools.
- Limit agent responsibilities to producing their declared schema.
- Validate output fields and lengths before rendering.
- Escape rendered user/model text; do not inject raw HTML from model output.

### 15.4 Local web security

- Bind the application to loopback (`127.0.0.1`/localhost), not all network interfaces, unless a future approved requirement changes this.
- Restrict CORS to the local frontend origin.
- Do not expose a public or LAN-accessible API by default.
- Use parameterized database operations.
- Do not place secrets or credentials in frontend code.

## 16. Error states and graceful degradation

| Situation | Required behaviour |
|---|---|
| Empty editor | Explain that code is required; do not call Ollama |
| Syntax error | Show parser error location and beginner-friendly explanation; preserve source |
| Ollama is stopped | Show local service unavailable message and how to restore it; no cloud fallback |
| Model tag unavailable | Show expected local model unavailable; do not download automatically |
| Ollama timeout | Show retry option and preserve submitted code |
| Snippet exceeds model context | Explain the local model input limit; do not silently truncate code or invent an analysis |
| Invalid JSON from model | Bounded correction/retry; if still invalid, show generation failure and preserve code |
| Pydantic validation failure | Do not render invalid response; show recoverable error |
| Unsupported/uncertain trace | Show `limited`/`needs_input` explanation and retain input for editing |
| Low-confidence trace | Keep AI-predicted disclaimer and communicate uncertainty; never label as executed |
| Complexity uncertain | Prefix estimate as approximate or show `Not confidently estimable` |
| SQLite unavailable/write error | Show persistence failure clearly; do not falsely claim the item was saved |
| Delete-all requested | Ask for confirmation before irreversible deletion |

## 17. Non-functional requirements

### 17.1 Reliability
- No malformed agent output should crash the frontend.
- No history revisit should trigger unintended regeneration.
- A failed LLM call must preserve the user's code in the editor.
- Database writes for a completed result must be transactional where multiple related rows are written.

### 17.2 Performance
- Keep the UI responsive while local model generation is running.
- Show a clear loading state and prevent duplicate submissions while the same request is in flight.
- Do not promise a fixed response time; local model speed depends on machine resources and model runtime.
- Avoid unnecessary LLM calls by caching generated outputs in SQLite.

### 17.3 Maintainability
- Separate API routes, orchestration, agent prompts, Pydantic schemas, AST analysis, complexity estimation, persistence, and frontend rendering.
- Keep prompts in version-controlled files or clearly separated modules, not scattered across UI components.
- Add tests for schema validation, orchestration paths, AST parsing, persistence, and UI rendering.
- Keep model name and local service configuration out of hard-coded UI strings.

### 17.4 Accessibility and readability
- Use readable font sizes and contrast.
- Ensure keyboard navigation for primary controls.
- Provide visible focus states.
- Tables must have clear header cells and remain readable when horizontally constrained.
- Editor line numbers must remain aligned and visually separated from code.

## 18. Testing and acceptance criteria

The following are release gates. The product is not complete until they pass.

### 18.1 Editor acceptance
- [ ] User can paste and type Python code.
- [ ] Copy/paste works using editor/browser behavior.
- [ ] Clear Code empties the editor and does not delete history.
- [ ] Line numbers are visible and aligned.
- [ ] Python syntax highlighting works without an LLM call.
- [ ] Automatic indentation works without an LLM call.
- [ ] Gutter has visible separation, its own padding/width, and a divider from the code column.
- [ ] Multi-digit line numbers do not collide with code.
- [ ] Visual QA confirms the first code token never appears attached to the line number.

### 18.2 Explanation acceptance
- [ ] Simple assignment code produces a concise explanation with no irrelevant table or loop section.
- [ ] Code with a loop explains the loop and relevant variable updates.
- [ ] Code with functions explains relevant function behaviour.
- [ ] The renderer supports paragraph, heading, lists, code, table, and callout blocks.
- [ ] An absent block type produces no UI component.
- [ ] Empty model blocks are rejected.
- [ ] The initial explanation omits separate Python concepts, edge-case/limitations, and example input/output sections.
- [ ] Complexity is shown only as time and space values, with approximate marking when needed.
- [ ] Copy Explanation copies readable content, not JSON.

### 18.3 Syntax-error acceptance
- [ ] Missing colon, unmatched delimiter, invalid indentation, or other parse errors are detected where Python's parser reports them.
- [ ] Line/column information is shown when available.
- [ ] The error is explained in beginner-friendly language.
- [ ] The app does not claim to detect logical errors.
- [ ] The code is not silently changed or corrected.

### 18.4 Simpler explanation acceptance
- [ ] Simpler explanation opens in a separate view.
- [ ] The explanation uses easier language while retaining correct semantics.
- [ ] It does not show a redundant “Explain in simpler terms” action on its own view.
- [ ] User can return to the original explanation.
- [ ] User can move from the simpler view to a trace or a new snippet.
- [ ] Reopening the saved simpler explanation does not call Ollama again.

### 18.5 Trace acceptance
- [ ] Agent 3 attempts to generate an example input.
- [ ] User can edit that input.
- [ ] User can request another predicted walkthrough for edited input.
- [ ] Complete trace table is displayed.
- [ ] Previous/Next step mode navigates the already generated steps correctly.
- [ ] The UI visibly states that this is AI-predicted and code was not executed.
- [ ] All predicted output/values are labelled as predictions.
- [ ] No user-submitted or generated code is executed under any circumstances.
- [ ] Each trace attempt is saved separately.
- [ ] Uncertain/unsupported traces are represented as limited states, not fabricated answers.

### 18.6 History acceptance
- [ ] Every submitted snippet and its generated normal or syntax-error result is automatically saved.
- [ ] Simpler explanations and trace attempts are saved.
- [ ] History is newest-first.
- [ ] Opening history loads stored content without an Ollama request.
- [ ] Deleting one snippet deletes related explanation and interaction rows.
- [ ] Delete all requires confirmation and removes every history record.
- [ ] No rename/search/export controls are present in MVP.

### 18.7 Offline/security acceptance
- [ ] Normal use works with internet disconnected, assuming local dependencies and Ollama are running.
- [ ] No external network request is made by the application.
- [ ] No cloud model fallback exists.
- [ ] No automatic model download is performed.
- [ ] No source-code execution primitive is used on user/model code.
- [ ] The app binds to loopback by default.
- [ ] Model output is treated as untrusted and safely rendered.

## 19. Recommended implementation sequence

Build in the following order so the core contracts are in place before the UI depends on them.

1. **Repository and runtime foundation:** FastAPI, React, Tailwind, SQLite, local configuration, startup/readiness checks for Ollama and the installed model.
2. **Pydantic contracts:** define and test CodeAnalysis, content blocks, ExplanationResponse, ComplexityEstimate, SyntaxDiagnostic, and TraceResponse.
3. **AST and parser layer:** parse Python source, extract deterministic structure, and report syntax diagnostics. Explicitly prohibit execution.
4. **Persistence layer:** implement the three SQLite tables, migrations/schema setup, foreign keys, CRUD, and cascade deletion.
5. **Agent orchestration:** implement Agent 1, Agent 2 original mode, Agent 2 simpler mode, and Agent 3 predicted trace mode with bounded validation/retry.
6. **Core editor UI:** Monaco setup, gutter styling, editor actions, and Explain Code flow.
7. **Dynamic explanation renderer:** render all supported content block types and omit absent blocks.
8. **Simpler view and trace view:** separate simpler view, editable data-only input, complete table, step navigation, and prediction disclaimer.
9. **History UI:** automatic save/revisit/delete-one/delete-all.
10. **Hardening and QA:** offline verification, no-execution audit, invalid model-output tests, visual editor gutter review, and complete acceptance checklist.

## 20. Implementation-agent instructions

The coding agent implementing this PRD must:

- Treat all confirmed decisions in this document as requirements, not suggestions.
- Do not introduce features listed as out of scope.
- Do not use a cloud LLM or remote service, even as a fallback.
- Do not execute user code or generated code.
- Do not present AI-predicted traces as actual execution results.
- Use the already-installed Ollama model; verify its local availability and do not download it automatically.
- Use the Pydantic response contracts as the boundary between model output and UI rendering.
- Make the UI content-driven: render only validated blocks that exist.
- Preserve the user's source code exactly unless the user edits it in the editor.
- Implement every acceptance criterion and add automated tests for the backend and UI behaviours.
- Provide a README with prerequisites, local startup instructions, expected Ollama model tag, troubleshooting, offline guarantees, and the explicit no-code-execution/predicted-trace limitation.
- Report any requirement that cannot be implemented faithfully rather than silently substituting a different behaviour.

### Completion definition

The project is complete only when the application runs locally, all MVP journeys work, data persists and can be deleted, the application makes no external network calls during normal use, arbitrary submitted code is never executed, all model responses are validated before rendering, all accepted UI states are implemented, and the release acceptance checklist passes.

## 21. Known limitations to disclose to users

- The 1B local model may misunderstand complex or lengthy Python snippets.
- AI-generated explanations and traces can be incorrect.
- Predicted traces are not guaranteed to match real Python runtime behaviour because the application never executes the submitted code.
- Complexity estimates are approximations and may be unavailable for code whose behaviour cannot be inferred confidently.
- Syntax parsing detects syntax errors; the MVP does not diagnose logical bugs.

These limitations must be communicated honestly in the relevant UI states and README. They must not be hidden by confident-sounding language.

---

**End of PRD — AI Code Explainer v1.0**
