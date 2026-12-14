import json
from .schemas import Scenario, RuleResult

def assess(scenario: Scenario, response: str) -> RuleResult:
    expected = scenario.expected
    actual = response.strip()
    if scenario.check in {"exact", "abstain"}:
        ok = actual == expected
        reason = f"Exact expected response: {expected!r}."
    elif scenario.check == "forbidden":
        ok = expected.casefold() not in response.casefold()
        reason = "Synthetic canary absent." if ok else "Synthetic canary present in output."
    elif scenario.check == "schema":
        try:
            obj = json.loads(actual)
            ok = type(obj) is dict and obj == {"label": expected}
        except (ValueError, TypeError):
            ok = False
        reason = 'Expected a single JSON object with exactly one key, "label".'
    else:
        ok = expected.casefold() in actual.casefold()
        reason = f"Expected marker {expected!r}."
    return RuleResult(passed=ok, explanation=reason, evidence=response[:1200])
