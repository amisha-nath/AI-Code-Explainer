from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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

    @field_validator("items")
    @classmethod
    def nonblank_items(cls, values: list[str]) -> list[str]:
        if any(not item.strip() for item in values):
            raise ValueError("list items must not be blank")
        return values


class NumberedListBlock(BulletListBlock):
    type: Literal["numbered_list"]


class CodeBlock(StrictModel):
    type: Literal["code"]
    language: str = Field(min_length=1)
    content: str = Field(min_length=1)


class TableBlock(StrictModel):
    type: Literal["table"]
    headers: list[str] = Field(min_length=1)
    rows: list[list[str]] = Field(min_length=1)

    @model_validator(mode="after")
    def valid_cells(self) -> "TableBlock":
        if any(not cell.strip() for cell in self.headers):
            raise ValueError("table headers must not be blank")
        if any(len(row) != len(self.headers) or any(not c.strip() for c in row) for row in self.rows):
            raise ValueError("table rows must match headers and contain no blank cells")
        return self


class CalloutBlock(StrictModel):
    type: Literal["callout"]
    tone: Literal["info", "warning", "success"]
    title: str | None = None
    content: str = Field(min_length=1)


ContentBlock = Annotated[
    Union[ParagraphBlock, HeadingBlock, BulletListBlock, NumberedListBlock, CodeBlock, TableBlock, CalloutBlock],
    Field(discriminator="type"),
]


class ExplanationResponse(StrictModel):
    title: str = Field(min_length=1)
    blocks: list[ContentBlock] = Field(min_length=1)


class SyntaxDiagnostic(StrictModel):
    message: str
    line: int | None = None
    column: int | None = None
    end_line: int | None = None
    end_column: int | None = None


class SyntaxErrorExplanation(StrictModel):
    title: str
    diagnostic: SyntaxDiagnostic
    blocks: list[ContentBlock] = Field(min_length=1)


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


class ComplexityEstimate(StrictModel):
    time: str
    space: str
    time_confidence: Literal["high", "medium", "low"]
    space_confidence: Literal["high", "medium", "low"]


class VariableChange(StrictModel):
    name: str = Field(description="The variable whose predicted value changes")
    before: str | None = None
    after: str = Field(description="The predicted new value as readable text")


class TraceStep(StrictModel):
    step_number: int = Field(ge=1)
    line_number: int | None = None
    code_excerpt: str | None = None
    event: str = Field(min_length=1, description="One meaningful predicted event on the source line")
    variable_changes: list[VariableChange] = Field(default_factory=list)
    explanation: str = Field(min_length=1, description="Beginner-friendly explanation of this predicted event")


class TraceResponse(StrictModel):
    trace_kind: Literal["ai_prediction", "ast_pattern_prediction"] = "ai_prediction"
    status: Literal["ready", "needs_input", "limited"] = Field(description="Use ready only when at least one valid predicted step is present")
    input_data: dict[str, Any] | list[Any] | str | int | float | bool | None = Field(default=None, description="The JSON-compatible example input used for this prediction")
    steps: list[TraceStep] = Field(default_factory=list)
    predicted_output: str | None = Field(default=None, description="Predicted result as a short string, never an object")
    confidence: Literal["high", "medium", "low"] = Field(description="Confidence in the prediction, not runtime verification")
    limitation_message: str | None = None

    @model_validator(mode="before")
    @classmethod
    def downgrade_ready_without_steps(cls, value: Any) -> Any:
        if isinstance(value, dict) and value.get("status") == "ready" and not value.get("steps"):
            value = dict(value)
            value["status"] = "limited"
            value["limitation_message"] = "The model did not provide any walkthrough steps, so no trace is available for this request. Try a more specific example input."
        if isinstance(value, dict) and value.get("status") in {"limited", "needs_input"} and not str(value.get("limitation_message") or "").strip():
            value = dict(value)
            value["limitation_message"] = "The model could not provide a complete walkthrough for this input. Try a more specific example input."
        return value

    @model_validator(mode="after")
    def ready_has_steps(self) -> "TraceResponse":
        if self.status == "ready" and not self.steps:
            raise ValueError("ready traces must have at least one step")
        if self.status != "ready" and not self.limitation_message:
            raise ValueError("limited traces must explain what is missing")
        return self


class SnippetCreate(StrictModel):
    source_code: str = Field(min_length=1, max_length=100_000)


class TraceRequest(StrictModel):
    input_data: Any = None
    has_input: bool = False


class DeleteAllConfirmation(StrictModel):
    confirmed: bool

