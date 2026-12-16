"""Validate recorded paired-review evidence and aggregate it into auditable JSON.

The runner's report subcommand calls this module without making model calls.

Input (schema_version 1):
  {"schema_version": 1, "method": str, "cases": [case, ...]}
  case:   id (unique int or str), mode (str, e.g. "mushrooms + mescaline"),
          kind ("text" | "browser"), task (short public title),
          reviews_expected (int >= 0), reviews (list of review),
          optional checks {"candidate": bool, "baseline": bool}, optional note (str),
          plus any other evidence fields (e.g. prompt, criterion), kept verbatim.
          reviews_expected == 0 marks an exact control: no reviews, both checks required.
  review: reviewer (str), order {"A": arm, "B": arm} with arms candidate/baseline,
          verdict {quality: "A"|"B"|"tie"|"unjudged", reason: str,
                   delivery: {"A": {status, reason}, "B": {status, reason}}}
          with status "pass"|"fail"|"unverified"; other review fields are kept verbatim.
          One reviewer may judge both orders, never the same order twice.

Output: the input with every case extended by
  quality:  "win"|"loss"|"tie" (all candidate-perspective votes agree),
            "disagreement" (complete votes differ), "unjudged" (a review is missing
            or a vote is unjudged), or "exact_control".
  delivery: {"candidate": status, "baseline": status} where status is
            "pass"|"fail"|"unverified"|"split". A failed check is "fail"; an exact
            control takes its check; otherwise all expected reviews must agree
            ("split" if not) and a missing review leaves "unverified".
and a summary list with one row per (mode, kind). Quality is a preference between
answers, independent of delivery; it is not an overall win.
"""

from typing import Any


SCHEMA_VERSION = 1
ARMS = ("candidate", "baseline")
LABELS = ("A", "B")
KINDS = ("text", "browser")
VOTES = ("A", "B", "tie", "unjudged")
STATUSES = ("pass", "fail", "unverified")
QUALITIES = ("win", "loss", "tie", "disagreement", "unjudged", "exact_control")
DELIVERIES = ("pass", "fail", "unverified", "split")
QUALITY_COUNTS = dict(
    zip(QUALITIES, ("wins", "losses", "ties", "disagreements", "unjudged", "exact_controls"))
)


def _require_text(value: Any, where: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where} must be a non-empty string")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_review(review: Any, where: str) -> None:
    if not isinstance(review, dict):
        raise ValueError(f"{where} must be an object")
    _require_text(review.get("reviewer"), f"{where}: reviewer")
    order = review.get("order")
    if (
        not isinstance(order, dict)
        or set(order) != set(LABELS)
        or any(arm not in ARMS for arm in order.values())
        or order["A"] == order["B"]
    ):
        raise ValueError(f"{where}: order must map A and B to candidate and baseline")
    verdict = review.get("verdict")
    if not isinstance(verdict, dict):
        raise ValueError(f"{where}: verdict must be an object")
    if verdict.get("quality") not in VOTES:
        raise ValueError(f"{where}: verdict quality must be one of {', '.join(VOTES)}")
    if not isinstance(verdict.get("reason"), str):
        raise ValueError(f"{where}: verdict reason must be a string")
    delivery = verdict.get("delivery")
    if not isinstance(delivery, dict) or set(delivery) != set(LABELS):
        raise ValueError(f"{where}: verdict delivery must have exactly A and B")
    for label in LABELS:
        entry = delivery[label]
        if not isinstance(entry, dict) or entry.get("status") not in STATUSES:
            raise ValueError(f"{where}: delivery {label} status must be one of {', '.join(STATUSES)}")
        if not isinstance(entry.get("reason"), str):
            raise ValueError(f"{where}: delivery {label} reason must be a string")


def _validate_case(case: Any, index: int) -> None:
    where = f"Case {index}"
    if not isinstance(case, dict):
        raise ValueError(f"{where} must be an object")
    if not (_is_int(case.get("id")) or isinstance(case.get("id"), str)):
        raise ValueError(f"{where}: id must be an int or string")
    where = f"Case {case['id']!r}"
    for derived in ("quality", "delivery"):
        if derived in case:
            raise ValueError(f"{where}: {derived} is derived and must not be recorded")
    _require_text(case.get("mode"), f"{where}: mode")
    _require_text(case.get("task"), f"{where}: task")
    if case.get("kind") not in KINDS:
        raise ValueError(f"{where}: kind must be one of {', '.join(KINDS)}")
    if "note" in case and not isinstance(case["note"], str):
        raise ValueError(f"{where}: note must be a string")
    checks = case.get("checks", {})
    if not isinstance(checks, dict) or not set(checks) <= set(ARMS):
        raise ValueError(f"{where}: checks may only contain candidate and baseline")
    if not all(isinstance(passed, bool) for passed in checks.values()):
        raise ValueError(f"{where}: checks must be booleans")
    expected, reviews = case.get("reviews_expected"), case.get("reviews")
    if not _is_int(expected) or expected < 0:
        raise ValueError(f"{where}: reviews_expected must be an integer >= 0")
    if not isinstance(reviews, list):
        raise ValueError(f"{where}: reviews must be a list")
    if len(reviews) > expected:
        raise ValueError(f"{where}: {len(reviews)} reviews exceed reviews_expected {expected}")
    if expected == 0 and set(checks) != set(ARMS):
        raise ValueError(f"{where}: an exact control needs candidate and baseline checks")
    seen: set[tuple[str, str]] = set()
    for position, review in enumerate(reviews, 1):
        _validate_review(review, f"{where} review {position}")
        key = (review["reviewer"], review["order"]["A"])
        if key in seen:
            raise ValueError(f"{where}: duplicate review by {key[0]} with candidate as {_label(review, 'candidate')}")
        seen.add(key)


def validate_evidence(evidence: Any) -> None:
    if not isinstance(evidence, dict):
        raise ValueError("Evidence must be a JSON object")
    if "summary" in evidence:
        raise ValueError("summary is derived and must not be recorded")
    if not _is_int(evidence.get("schema_version")) or evidence["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}")
    _require_text(evidence.get("method"), "method")
    cases = evidence.get("cases")
    if not isinstance(cases, list):
        raise ValueError("cases must be a list")
    ids: set[str] = set()
    for index, case in enumerate(cases, 1):
        _validate_case(case, index)
        # 1 and "1" are distinct JSON values but name the same case to a reader.
        key = str(case["id"])
        if key in ids:
            raise ValueError(f"Duplicate case id {case['id']!r}")
        ids.add(key)


def _label(review: dict[str, Any], arm: str) -> str:
    return next(label for label, mapped in review["order"].items() if mapped == arm)


def _candidate_vote(review: dict[str, Any]) -> str:
    vote = review["verdict"]["quality"]
    if vote in ("tie", "unjudged"):
        return vote
    return "win" if review["order"][vote] == "candidate" else "loss"


def judge_quality(case: dict[str, Any]) -> str:
    reviews = case["reviews"]
    if case["reviews_expected"] == 0:
        return "exact_control"
    votes = {_candidate_vote(review) for review in reviews}
    if len(reviews) < case["reviews_expected"] or "unjudged" in votes:
        return "unjudged"
    return votes.pop() if len(votes) == 1 else "disagreement"


def judge_delivery(case: dict[str, Any], arm: str) -> str:
    checked = case.get("checks", {}).get(arm)
    if checked is False:
        return "fail"
    if case["reviews_expected"] == 0:
        return "pass"
    if len(case["reviews"]) < case["reviews_expected"]:
        return "unverified"
    statuses = {review["verdict"]["delivery"][_label(review, arm)]["status"] for review in case["reviews"]}
    return statuses.pop() if len(statuses) == 1 else "split"


def summarize(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for case in cases:
        key = (case["mode"], case["kind"])
        row = rows.setdefault(key, {
            "mode": key[0],
            "kind": key[1],
            "requests": 0,
            "quality": {name: 0 for name in QUALITY_COUNTS.values()},
            "delivery": {arm: {status: 0 for status in DELIVERIES} for arm in ARMS},
        })
        row["requests"] += 1
        row["quality"][QUALITY_COUNTS[case["quality"]]] += 1
        for arm in ARMS:
            row["delivery"][arm][case["delivery"][arm]] += 1
    return [rows[key] for key in sorted(rows)]


def build_report(evidence: Any) -> dict[str, Any]:
    validate_evidence(evidence)
    cases = [
        {
            **case,
            "quality": judge_quality(case),
            "delivery": {arm: judge_delivery(case, arm) for arm in ARMS},
        }
        for case in evidence["cases"]
    ]
    return {**evidence, "summary": summarize(cases), "cases": cases}

