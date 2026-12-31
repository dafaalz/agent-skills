#!/usr/bin/env python3
"""Atomic binary LLM-as-a-judge verifier with verbatim quote grounding and kappa gate."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Callable


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass(frozen=True)
class Criterion:
    id: str
    question: str
    require_quote_when_true: bool = True


def build_judge_prompt(candidate_response: str, criteria: list[Criterion]) -> str:
    spec = [{"id": c.id, "question": c.question} for c in criteria]
    return (
        "Grade the candidate response strictly on each binary criterion.\n"
        "Return ONLY valid JSON with shape: "
        '{"results": [{"id": str, "pass": bool, "quote": str, "reason": str}]}.\n'
        "When pass is true, quote MUST be an exact verbatim substring copied from the candidate response.\n\n"
        f"Criteria:\n{json.dumps(spec, indent=2)}\n\n"
        f"Candidate response:\n<<<\n{candidate_response}\n>>>\n"
    )


def verify_judge_output(
    raw_json: str,
    candidate_response: str,
    criteria: list[Criterion],
) -> tuple[bool, list[dict[str, object]]]:
    parsed = json.loads(raw_json)
    by_id = {row["id"]: row for row in parsed.get("results", [])}
    norm_resp = _norm_ws(candidate_response)
    checked: list[dict[str, object]] = []
    all_ok = True

    for crit in criteria:
        row = by_id.get(crit.id)
        if not row or not isinstance(row.get("pass"), bool):
            checked.append({"id": crit.id, "pass": False, "error": "missing_or_invalid_bool"})
            all_ok = False
            continue

        passed = row["pass"]
        raw_quote = row.get("quote")
        quote = raw_quote if isinstance(raw_quote, str) else ""
        raw_reason = row.get("reason")
        reason = raw_reason if isinstance(raw_reason, str) else ""
        grounded = True
        if passed and crit.require_quote_when_true:
            grounded = bool(quote.strip()) and (_norm_ws(quote) in norm_resp)
            if not grounded:
                passed = False

        checked.append(
            {
                "id": crit.id,
                "pass": passed,
                "grounded": grounded,
                "quote": quote,
                "reason": reason,
            }
        )
        if not passed:
            all_ok = False

    return all_ok, checked


def cohens_kappa(human_labels: list[bool], judge_labels: list[bool]) -> dict[str, float]:
    if len(human_labels) != len(judge_labels) or not human_labels:
        raise ValueError("label lists must be non-empty and equal length")

    tp = sum(1 for h, j in zip(human_labels, judge_labels) if h and j)
    tn = sum(1 for h, j in zip(human_labels, judge_labels) if not h and not j)
    fp = sum(1 for h, j in zip(human_labels, judge_labels) if not h and j)
    fn = sum(1 for h, j in zip(human_labels, judge_labels) if h and not j)
    n = len(human_labels)

    p_o = (tp + tn) / n
    p_yes = ((tp + fn) / n) * ((tp + fp) / n)
    p_no = ((tn + fp) / n) * ((tn + fn) / n)
    p_e = p_yes + p_no
    kappa = 1.0 if p_e == 1.0 else (p_o - p_e) / (1.0 - p_e)
    tpr = tp / (tp + fn) if (tp + fn) else 1.0
    tnr = tn / (tn + fp) if (tn + fp) else 1.0
    return {"kappa": kappa, "tpr": tpr, "tnr": tnr, "agreement": p_o}


def run_calibration_gate(
    samples: list[tuple[str, list[Criterion], bool]],
    call_judge_fn: Callable[[str], str],
    min_kappa: float = 0.85,
) -> tuple[bool, dict[str, float]]:
    human: list[bool] = []
    judge: list[bool] = []
    for response_text, criteria, expected_pass in samples:
        prompt = build_judge_prompt(response_text, criteria)
        raw = call_judge_fn(prompt)
        verdict, _ = verify_judge_output(raw, response_text, criteria)
        human.append(expected_pass)
        judge.append(verdict)
    stats = cohens_kappa(human, judge)
    passed = stats["kappa"] >= min_kappa and min(stats["tpr"], stats["tnr"]) >= 0.85
    return passed, stats
