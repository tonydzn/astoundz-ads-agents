#!/usr/bin/env python3
"""Thompson-sampling budget allocation for creative / landing page tests.

Each variant is modeled as Beta(1 + successes, 1 + failures). We sample many times and
estimate each variant's probability of being the best. The budget split follows those
probabilities, but every variant keeps a guaranteed minimum share until it has enough volume.

Rules returned per variant:
  WINNER  - probability of being best >= --win-threshold and every variant has >= --min-trials
  STOP    - probability of being best < --stop-threshold and this variant has >= --min-trials
  KEEP    - otherwise

The bandit only redistributes budget INSIDE the approved test budget (see playbooks/governance.md).

Examples:
  python3 tools/bandit.py --variants "hook_a:18:620,hook_b:31:640,hook_c:9:600" --budget 150
  python3 tools/bandit.py --file variants.json --json      # [{"name": "...", "successes": 10, "trials": 400}, ...]
"""
import argparse
import json
import random
import sys
from typing import Dict, List, Optional


def parse_variants(spec: str) -> List[Dict]:
    out = []
    for chunk in spec.split(","):
        name, s, t = chunk.strip().split(":")
        out.append({"name": name, "successes": int(s), "trials": int(t)})
    return out


def validate(variants: List[Dict]) -> None:
    if len(variants) < 2:
        raise ValueError("need at least 2 variants")
    names = [v["name"] for v in variants]
    if len(set(names)) != len(names):
        raise ValueError("variant names must be unique")
    for v in variants:
        if v["trials"] < 0 or v["successes"] < 0 or v["successes"] > v["trials"]:
            raise ValueError(f"invalid counts for {v['name']}: 0 <= successes <= trials")


def prob_best(variants: List[Dict], draws: int = 20000, seed: Optional[int] = None) -> List[float]:
    rng = random.Random(seed)
    wins = [0] * len(variants)
    params = [(1 + v["successes"], 1 + v["trials"] - v["successes"]) for v in variants]
    for _ in range(draws):
        samples = [rng.betavariate(a, b) for a, b in params]
        wins[samples.index(max(samples))] += 1
    return [w / draws for w in wins]


def allocate(probs: List[float], min_share: float) -> List[float]:
    k = len(probs)
    if min_share * k >= 1:
        return [1.0 / k] * k
    free = 1.0 - min_share * k
    total = sum(probs) or 1.0
    return [min_share + free * p / total for p in probs]


def run(
    variants: List[Dict],
    budget: Optional[float] = None,
    min_share: float = 0.10,
    min_trials: int = 300,
    win_threshold: float = 0.95,
    stop_threshold: float = 0.05,
    draws: int = 20000,
    seed: Optional[int] = None,
) -> Dict:
    validate(variants)
    probs = prob_best(variants, draws, seed)
    all_mature = all(v["trials"] >= min_trials for v in variants)

    # Variants marked STOP get no share; the rest are re-split with the floor.
    decisions = []
    for v, p in zip(variants, probs):
        if all_mature and p >= win_threshold:
            decisions.append("WINNER")
        elif v["trials"] >= min_trials and p < stop_threshold:
            decisions.append("STOP")
        else:
            decisions.append("KEEP")

    active = [i for i, d in enumerate(decisions) if d != "STOP"]
    shares = [0.0] * len(variants)
    alloc = allocate([probs[i] for i in active], min_share if len(active) > 1 else 0.0)
    for i, s in zip(active, alloc):
        shares[i] = s

    rows = []
    for v, p, d, s in zip(variants, probs, decisions, shares):
        rate = v["successes"] / v["trials"] if v["trials"] else 0.0
        row = {
            "name": v["name"],
            "successes": v["successes"],
            "trials": v["trials"],
            "observed_rate": round(rate, 4),
            "prob_best": round(p, 4),
            "decision": d,
            "share": round(s, 4),
        }
        if budget is not None:
            row["budget"] = round(budget * s, 2)
        rows.append(row)
    return {"variants": rows, "min_trials": min_trials, "all_variants_mature": all_mature}


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--variants", help='"name:successes:trials,..." (e.g. conversions:clicks)')
    g.add_argument("--file", help="JSON file with a list of {name, successes, trials}")
    p.add_argument("--budget", type=float, help="Approved test budget to split (daily or total)")
    p.add_argument("--min-share", type=float, default=0.10)
    p.add_argument("--min-trials", type=int, default=300)
    p.add_argument("--win-threshold", type=float, default=0.95)
    p.add_argument("--stop-threshold", type=float, default=0.05)
    p.add_argument("--draws", type=int, default=20000)
    p.add_argument("--seed", type=int)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    try:
        if a.file:
            with open(a.file) as f:
                variants = json.load(f)
        else:
            variants = parse_variants(a.variants)
        r = run(variants, a.budget, a.min_share, a.min_trials, a.win_threshold, a.stop_threshold, a.draws, a.seed)
    except (ValueError, KeyError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    print(f"{'variant':<16}{'rate':>8}{'P(best)':>10}{'share':>8}{'budget':>10}  decision")
    for v in r["variants"]:
        b = f"${v['budget']:,.2f}" if "budget" in v else "-"
        print(f"{v['name']:<16}{v['observed_rate']:>8.2%}{v['prob_best']:>10.1%}{v['share']:>8.0%}{b:>10}  {v['decision']}")
    if not r["all_variants_mature"]:
        print(f"Note: no winner can be declared until every variant has >= {r['min_trials']} trials.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
