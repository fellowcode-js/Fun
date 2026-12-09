#!/usr/bin/env python3
"""Turns the QA bot's JSON reports (app/build/qa/*.json) into a 100-point scorecard.

The rubric is the project's own: it measures what the headless bot can observe (stability, rules, economy, balance,
pacing, coverage, performance budget, build). It cannot measure how the game feels in a headset.
Usage: python3 qa/score.py [--json out.json] [--min 98]
"""
import glob, json, os, sys, collections

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "build", "qa")

def load():
    findings, rows, metrics, cov = {}, [], {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, "qa-*.json"))):
        d = json.load(open(f))
        for x in d.get("findings", []):
            k = x["key"]
            if k in findings: findings[k]["count"] += x["count"]
            else: findings[k] = x
        rows += d.get("rows", [])
        for k, v in d.get("metrics", {}).items():
            if "peak" in k or ".max" in k: metrics[k] = max(metrics.get(k, 0), v)
            else: metrics.setdefault(k, v)
        for g, v in d.get("coverage", {}).items():
            c = cov.setdefault(g, [set(), 0])
            c[0] |= set(v.get("items", [])); c[1] = max(c[1], v["of"])
    return findings, rows, metrics, cov

def band(x, lo, hi): return lo <= x <= hi

def main():
    findings, rows, metrics, cov = load()
    f = list(findings.values())
    sev = lambda s, cats=None: [x for x in f if x["sev"] == s and (cats is None or x["cat"] in cats)]
    score = {}
    notes = []

    # 1 stability: no crashes, nothing leaked, nothing corrupt (30)
    stab = {"crash", "net", "script", "lifetime", "combat", "perf", "rig", "lifetime", "stats", "assembly", "blueprint"}
    s = 30 - 8 * len(sev(3, stab)) - 3 * len(sev(2, stab)) - 1 * len(sev(1, stab))
    score["stability"] = (max(0, s), 30)

    # 2 rules and economy (15)
    s = 15 - 5 * len(sev(3, {"economy", "rules"})) - 3 * len(sev(2, {"economy", "rules"})) - 1 * len(sev(1, {"economy", "rules"}))
    score["rules_economy"] = (max(0, s), 15)

    # 3 balance (15): preset win rates, draws, weapon outliers, the player can win
    s = 15
    rates = {k.split(".")[-1]: v for k, v in metrics.items() if k.startswith("balance.winrate.")}
    for name, r in rates.items():
        if not band(r, 0.05, 0.90): s -= 3; notes.append(f"preset {name} wins {r:.0%} of duels")
    if metrics.get("balance.drawShare", 0) > 0.35: s -= 2; notes.append("too many drawn duels")
    s -= 2 * len([x for x in f if x["key"].startswith("weapon-no-damage")])
    s -= 2 * len([x for x in f if x["key"].startswith("weapon-overtuned")])
    s -= 1 * len([x for x in f if x["key"].startswith("weapon-weak")])
    hunters = [r for r in rows if r["style"] == "HUNTER" and r["mode"] != "SURVIVAL" and r["skill"] <= 1 and r.get("sim", 0) > 20]
    if hunters:
        dps = sum(r["dealt"] for r in hunters) / sum(r["sim"] for r in hunters)
        kpm = 60 * sum(r["kills"] for r in hunters) / sum(r["sim"] for r in hunters)
        metrics["player.hunterDpsDealt"] = dps; metrics["player.hunterKillsPerMin"] = kpm
        if dps < 20: s -= 3; notes.append(f"a competent player deals only {dps:.0f} damage per second to bots")
        if kpm < 0.8: s -= 2; notes.append(f"a competent player gets {kpm:.1f} kills a minute")
    score["balance"] = (max(0, s), 15)

    # 4 pacing (10)
    s = 10
    legend = metrics.get("pacing.matchesToLegend")
    if legend is not None and not band(legend, 120, 600): s -= 5; notes.append(f"Legend rank after {legend:.0f} matches")
    r1 = metrics.get("pacing.matchesToRank1")
    if r1 is not None and not band(r1, 3, 25): s -= 5; notes.append(f"first rank-up after {r1:.0f} matches")
    score["pacing"] = (max(0, s), 10)

    # 5 coverage (15): share of modes/maps/skills/styles/commands/parts/weapons the bot touched
    parts = [min(1.0, len(items) / of) if of else 1.0 for g, (items, of) in cov.items() if g in ("mode", "map", "skill", "style", "parts", "weapons", "commands")]
    cov_frac = sum(parts) / len(parts) if parts else 0
    score["coverage"] = (round(15 * cov_frac, 1), 15)

    # 6 performance budget (10): no leaks, bounded entity counts, per-frame work
    s = 10
    peak = metrics.get("perf.peakLive", 0)
    if peak > 2500: s -= 4; notes.append(f"peak live entities {peak:.0f}")
    elif peak > 1500: s -= 2
    churn = metrics.get("perf.createdPerSecond.max", 0)
    if churn > 400: s -= 3; notes.append(f"{churn:.0f} entities created per second")
    s -= 3 * len([x for x in f if x["cat"] == "perf"])
    score["performance"] = (max(0, s), 10)

    # 7 build (5): the bot ran everything and the unit tests were green
    s = 5 if rows and os.environ.get("QA_TESTS_GREEN", "1") == "1" else 0
    score["build"] = (s, 5)

    total = sum(v[0] for v in score.values())
    print("=" * 56)
    for k, (v, mx) in score.items(): print(f"  {k:<16} {v:>5.1f} / {mx}")
    print("-" * 56)
    print(f"  TOTAL            {total:>5.1f} / 100")
    print("=" * 56)
    open_ = [x for x in f]
    if open_:
        print("open findings:")
        for x in sorted(open_, key=lambda x: -x["sev"]): print(f"  sev{x['sev']} [{x['cat']}] {x['key']}: {x['msg'][:140]}  x{x['count']}")
    for n in notes: print("note:", n)
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        json.dump({"total": total, "parts": {k: list(v) for k, v in score.items()}, "findings": f, "notes": notes, "metrics": metrics}, open(out, "w"), indent=2)
    if "--min" in sys.argv and total < float(sys.argv[sys.argv.index("--min") + 1]): sys.exit(1)

if __name__ == "__main__":
    main()
