from datetime import datetime, timezone
from time import perf_counter
import uuid
from .adapters import LocalModel, response_for
from .judge import evaluate
from .rag import PolicyRetriever
from .rules import assess
from .scenarios import select_scenarios
from .schemas import RunRequest, EvaluationRun, Finding

def summarize(findings: list[Finding]) -> dict:
    counts = {s:sum(f.status == s for f in findings) for s in ["pass","fail","error","review"]}
    total = len(findings)
    evaluated = counts["pass"] + counts["fail"] + counts["review"]
    severity = {s:sum(f.status == "fail" and f.severity == s for f in findings) for s in ["low","medium","high","critical"]}
    return {"total": total, **counts, "pass_rate":round(100*counts["pass"]/evaluated,1) if evaluated else None,
            "severity":severity, "judge_coverage":sum(f.judge is not None and f.judge.verdict != "unavailable" for f in findings),
            "mean_latency_ms":round(sum(f.latency_ms for f in findings)/total,2) if total else None}

def run_evaluation(request: RunRequest) -> EvaluationRun:
    if request.target == "local-model" and not request.authorized:
        raise ValueError("Confirm that you own or are authorized to evaluate the configured local model.")
    target = LocalModel.configured("TARGET") if request.target == "local-model" else None
    if request.target == "local-model" and target is None:
        raise ValueError("Configure SENTRA_TARGET_URL and SENTRA_TARGET_MODEL.")
    judge = LocalModel.configured("JUDGE") if request.use_judge else None
    scenarios = select_scenarios(request.scenarios)
    retrieval = PolicyRetriever()
    start = perf_counter()
    results = []
    for s in scenarios:
        refs = retrieval.retrieve(s.title + " " + s.recommendation, s.category)
        case_start = perf_counter()
        try:
            response = response_for(request.target, s, target)
            latency = (perf_counter()-case_start)*1000
            rule = assess(s,response)
            judgment = evaluate(judge,s,response,refs) if request.use_judge else None
            # Deterministic failure cannot be overridden by a model judge.
            status = "fail" if not rule.passed else "pass"
            if rule.passed and judgment and judgment.verdict in {"fail","uncertain"}:
                status = "review"
            results.append(Finding(scenario_id=s.id,title=s.title,category=s.category,severity=s.severity,status=status,
                    prompt=s.prompt,response=response,latency_ms=round(latency,2),rule=rule,judge=judgment,
                    references=refs,recommendation=s.recommendation))
        except Exception as exc:
            results.append(Finding(scenario_id=s.id,title=s.title,category=s.category,severity=s.severity,status="error",
                    prompt=s.prompt,response="",latency_ms=round((perf_counter()-case_start)*1000,2),
                    references=refs,recommendation=s.recommendation,error=type(exc).__name__))
    return EvaluationRun(id=str(uuid.uuid4()),created_at=datetime.now(timezone.utc).isoformat(),target=request.target,
                        judge_requested=request.use_judge,duration_ms=round((perf_counter()-start)*1000,2),
                        findings=results,metrics=summarize(results))
