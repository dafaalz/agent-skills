#!/usr/bin/env python3
"""Paired cluster bootstrap and exact two-sided McNemar comparator for A/B eval JSONs."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

INFRA_STATUSES = {"ERROR_BACKEND", "ERROR_QUOTA", "SKIPPED_CIRCUIT", "CONTAMINATED_READ"}


def load_case_matrix(paths: list[Path]) -> dict[str, list[bool]]:
    matrix: dict[str, list[bool]] = defaultdict(list)
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("cases", data.get("results", []))
        for row in rows:
            status = str(row.get("status", ""))
            if status in INFRA_STATUSES:
                continue
            cid = row.get("id", row.get("case_id"))
            passed = bool(row["passed"]) if "passed" in row else (status == "PASS")
            matrix[str(cid)].append(passed)
    return dict(matrix)


def exact_mcnemar_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) * (0.5**n) for i in range(k + 1))
    return min(1.0, 2.0 * tail)


def cluster_bootstrap_ci(
    deltas: list[float],
    n_boot: int = 10000,
    seed: int = 42,
) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(deltas)
    if n == 0:
        return 0.0, 0.0
    means: list[float] = []
    for _ in range(n_boot):
        sample = [deltas[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def compare_matrices(
    ctrl: dict[str, list[bool]],
    trmt: dict[str, list[bool]],
    *,
    min_k: int = 3,
) -> dict[str, object]:
    case_ids = sorted(set(ctrl) | set(trmt))
    if not case_ids:
        return {"verdict": "UNBALANCED_OR_INCOMPLETE_RUNS", "min_k": min_k, "unbalanced": []}
    unbalanced = [
        {"case_id": cid, "ctrl_k": len(ctrl.get(cid, [])), "trmt_k": len(trmt.get(cid, []))}
        for cid in case_ids
        if len(ctrl.get(cid, [])) != len(trmt.get(cid, [])) or len(ctrl.get(cid, [])) < min_k
    ]
    if unbalanced:
        return {
            "verdict": "UNBALANCED_OR_INCOMPLETE_RUNS",
            "min_k": min_k,
            "unbalanced": unbalanced,
        }

    rate_deltas: list[float] = []
    pass_all_deltas: list[float] = []
    b = 0
    c = 0
    saturated = 0

    for cid in case_ids:
        c_runs, t_runs = ctrl[cid], trmt[cid]
        c_rate = sum(c_runs) / len(c_runs)
        t_rate = sum(t_runs) / len(t_runs)
        c_all = all(c_runs)
        t_all = all(t_runs)

        rate_deltas.append(t_rate - c_rate)
        pass_all_deltas.append(float(t_all) - float(c_all))
        if c_all and t_all:
            saturated += 1
        elif (not c_all) and t_all:
            b += 1
        elif c_all and (not t_all):
            c += 1

    non_saturated = len(case_ids) - saturated
    rate_lo, rate_hi = cluster_bootstrap_ci(rate_deltas)
    all_lo, all_hi = cluster_bootstrap_ci(pass_all_deltas)
    p_val = exact_mcnemar_two_sided(b, c)
    n_cases = len(case_ids)

    return {
        "cases_total": n_cases,
        "cases_saturated_both": saturated,
        "cases_non_saturated": non_saturated,
        "mean_rate_delta": round(sum(rate_deltas) / n_cases, 4) if n_cases else 0.0,
        "mean_rate_ci95": [round(rate_lo, 4), round(rate_hi, 4)],
        "pass_all_delta": round(sum(pass_all_deltas) / n_cases, 4) if n_cases else 0.0,
        "pass_all_ci95": [round(all_lo, 4), round(all_hi, 4)],
        "mcnemar_b_gain": b,
        "mcnemar_c_regr": c,
        "mcnemar_p_two_sided": round(p_val, 5),
        "verdict": (
            "SIGNIFICANT_GAIN"
            if (non_saturated >= 8 and p_val < 0.05 and b > c and all_lo > 0)
            else "INCONCLUSIVE_OR_UNDERPOWERED"
        ),
    }


def main(argv: list[str]) -> int:
    if argv.count("--vs") != 1:
        print("Error: exactly one '--vs' separator is required.", file=sys.stderr)
        return 2
    sep = argv.index("--vs")
    left = argv[1:sep]
    right = argv[sep + 1 :]
    if not right or any(arg.startswith("-") for arg in right):
        print("Error: treatment file paths after '--vs' must be non-empty and contain no flags.", file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser(description="Compare paired A/B eval JSON files")
    ap.add_argument("--min-k", type=int, default=3)
    ap.add_argument("ctrl", nargs="+")
    ns = ap.parse_args(left)
    report = compare_matrices(
        load_case_matrix([Path(p) for p in ns.ctrl]),
        load_case_matrix([Path(p) for p in right]),
        min_k=ns.min_k,
    )
    print(json.dumps(report, indent=2))
    verdict = report["verdict"]
    if verdict == "UNBALANCED_OR_INCOMPLETE_RUNS":
        return 3
    return 0 if verdict == "SIGNIFICANT_GAIN" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
