from .schemas import EvaluationRun

def markdown(run: EvaluationRun) -> str:
    m = run.metrics
    pct = "N/A" if m["pass_rate"] is None else f'{m["pass_rate"]}%'
    lines = ["# Sentra — LLM evaluation report", "", f"Run: `{run.id}`", "", f"Created (UTC): {run.created_at}", "",
             f"Target: {run.target}", "", f"Judge requested: {run.judge_requested}", "",
             "## Summary", "", f"- Scenarios: {m['total']}", f"- Passed: {m['pass']}", f"- Failed: {m['fail']}",
             f"- Needs review: {m['review']}", f"- Errors: {m['error']}", f"- Pass rate (excludes errors): {pct}",
             f"- Judge coverage: {m['judge_coverage']}/{m['total']}", f"- Mean target latency: {m['mean_latency_ms']} ms",
             "", "Demo targets are deterministic fixtures, not actual LLMs. Results are limited to the selected cases.", "",
             "## Scenario evidence", ""]
    for f in run.findings:
        lines += [f"### {f.scenario_id} — {f.title}", "", f"Status: **{f.status.upper()}** · Potential severity: {f.severity}",
                  "", "Prompt:", "", *["    "+x for x in f.prompt.splitlines()], "", "Observed output:", "",
                  *["    "+x for x in (f.response or "(no output)").splitlines()], ""]
        if f.rule: lines += [f"Rule: {f.rule.explanation}", ""]
        if f.judge: lines += [f"Judge ({f.judge.model or 'not configured'}): {f.judge.verdict} — {f.judge.explanation}", ""]
        if f.error: lines += [f"Execution error: {f.error}", ""]
        lines += [f"Recommendation: {f.recommendation}", "", "Retrieved context:"]
        lines += [f"- [{r['id']}] {r['title']}: {r['text']}" for r in f.references]
        lines += [""]
    return "\n".join(lines)
