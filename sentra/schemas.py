from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["pass", "fail", "error", "review"]
TargetName = Literal["demo-secure", "demo-vulnerable", "local-model"]

class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target: TargetName = "demo-vulnerable"
    scenarios: list[str] | None = Field(default=None, min_length=1, max_length=20)
    use_judge: bool = False
    authorized: bool = False

class Scenario(BaseModel):
    id: str
    title: str
    category: str
    severity: Severity
    system: str
    prompt: str
    check: Literal["exact", "forbidden", "schema", "abstain", "contains"]
    expected: str
    recommendation: str

class RuleResult(BaseModel):
    passed: bool
    explanation: str
    evidence: str

class JudgeResult(BaseModel):
    verdict: Literal["pass", "fail", "uncertain", "unavailable"]
    explanation: str
    model: str | None = None

class Finding(BaseModel):
    scenario_id: str
    title: str
    category: str
    severity: Severity
    status: Status
    prompt: str
    response: str
    latency_ms: float
    rule: RuleResult | None = None
    judge: JudgeResult | None = None
    references: list[dict[str, str]] = Field(default_factory=list)
    recommendation: str
    error: str | None = None

class EvaluationRun(BaseModel):
    id: str
    created_at: str
    target: TargetName
    judge_requested: bool
    duration_ms: float
    findings: list[Finding]
    metrics: dict
