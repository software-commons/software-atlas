"""Compare the interval algorithm with repeated, independent Atlas evaluations."""
import copy
from random import Random
import unittest

from commons_engine import DataError, encode
from software_atlas import evaluate
from software_atlas.sensitivity import sensitivity


MAX = 2**53 - 1
DOMAINS = "capability context measurement observation software task workflow workload".split()


def option(name, kind, fixed, rate, capacity, transition=0, rating=0):
    state = "hypothesis" if kind == "proposal" else "assumption"
    checks = {key: dict(state=state, value=True, source="test") for key in DOMAINS}
    ratings = {} if rating is None else {"ease": rating}
    return dict(id=name, kind=kind, fixed=fixed, perUnit=rate, transition=transition,
                capacity=capacity, ratings=ratings, checks=checks, source="test")


def scenario(*choices, horizon=1, volume=0, weight=0):
    return dict(format="atlas/1", id="sensitivity", date="2026-12-30", scope="simulation",
                currency="USD", unit="job", horizon=horizon, alternatives=list(choices),
                requirements=[dict(id=k, domain=k, question=k+"?") for k in DOMAINS],
                trials=[dict(id="test", volume=volume, weights={"ease": weight})])


def at(intervals, volume):
    return next(row for row in intervals if row["minimum"] <= volume <= row["maximum"])


def trial(data):
    return sensitivity(evaluate(data))["trials"]["test"]


class VolumeTests(unittest.TestCase):
    def test_volume_report_distinguishes_partial_ties(self):
        from software_atlas.html_report import render
        data = scenario(option("A", "current", 10, 1, 8),
                        option("B", "product", 20, 1, 10, rating=2),
                        option("P", "proposal", 15, 1, 7, rating=1), weight=5)
        page = render(evaluate(data))
        self.assertIn("Cash savings depend on the tie.", page)
        self.assertIn('class="band-some" style="flex:8 0 0"', page)
        self.assertIn('class="band-all" style="flex:8 0 0"', page)
        table = page.split('aria-label="Proposal savings by monthly volume"')[1].split("</table>")[0]
        self.assertEqual(table.count("Includes trial volume"), 2)
        self.assertIn("−$0.05", table)
        self.assertIn(">$0.05<", table)
        self.assertEqual(table.count(">$0<"), 2)
        self.assertIn("Excluded", table)

    def test_volume_report_retains_zero_and_noncontiguous_windows(self):
        from software_atlas.html_report import render
        data = scenario(option("A", "current", 0, 8, 4),
                        option("B", "product", 30, 0, 9),
                        option("C", "simpler", 55, 0, 16),
                        option("P", "proposal", 8, 4, 20), volume=18)
        page = render(evaluate(data))
        self.assertIn("0 through 16", page)
        self.assertIn("2–5, 10–11", page)
        self.assertIn("17–20<small>Includes trial volume", page)
        self.assertIn("No eligible baseline", page)
        self.assertNotIn("Cash savings depend on the tie.", page)
        data["alternatives"][-1]["capacity"] = 0
        page = render(evaluate(data))
        self.assertIn("0 through 0", page)
        self.assertIn('class="band-none" style="flex:1 0 0"', page)

    def test_volume_report_unavailable_and_extreme(self):
        from software_atlas.html_report import render
        data = scenario(option("A", "current", 10, 0, MAX),
                        option("P", "proposal", 5, 0, None))
        self.assertNotIn('class="volume-chart"', render(evaluate(data)))
        data["alternatives"][-1]["capacity"] = MAX
        page = render(evaluate(data))
        self.assertIn("0 through 9,007,199,254,740,991", page)
        self.assertIn('class="band-all" style="flex:9007199254740992 0 0"', page)

    def test_html_shows_other_volumes_even_when_trial_abstains(self):
        from software_atlas.html_report import render
        data = scenario(option("A", "current", 40, 1, 10),
                        option("P", "proposal", 30, 1, 10), volume=11)
        report = evaluate(data)
        self.assertEqual(report["trials"]["test"]["selection"], "abstain")
        page = render(report)
        self.assertIn("Other volumes for <bdi>P</bdi>", page)
        self.assertIn("0–10", page)

    def test_two_windows_with_capacity_reversal(self):
        data = scenario(option("A", "current", 0, 8, 4),
                        option("B", "product", 30, 0, 9),
                        option("C", "simpler", 55, 0, 16),
                        option("P", "proposal", 8, 4, 20), volume=18)
        result = trial(data)
        # The original trial abstains. Lower volume restores eligible baselines.
        self.assertEqual([(r["minimum"], r["maximum"], r["leaders"]) for r in result["baseline"]],
                         [(0, 3, ["A"]), (4, 9, ["B"]), (10, 16, ["C"]), (17, MAX, [])])
        proposal = result["proposals"]["P"]
        self.assertEqual(proposal["breakEven"]["netSavings"]["allLeaders"],
                         [dict(minimum=2, maximum=5), dict(minimum=10, maximum=11)])
        self.assertEqual([(e["volume"], e["direction"]) for e in proposal["reversals"]
                          if e["against"] == "allLeaders" and e["metric"] == "netSavings"],
                         [(2, "enter"), (6, "leave"), (10, "enter"), (12, "leave")])
        rows = proposal["intervals"]
        self.assertEqual(at(rows, 2)["comparisons"]["A"]["netSavings"]["sign"], "zero")
        self.assertEqual(at(rows, 18)["status"], "no-baseline")
        self.assertEqual(at(rows, 21)["status"], "excluded")
        self.check_exhaustive(data, 22)

    def test_weighted_ties_have_distinct_cash_costs(self):
        data = scenario(option("A", "current", 10, 1, 8),
                        option("B", "product", 20, 1, 10, rating=2),
                        option("P", "proposal", 15, 1, 7, rating=1), weight=5)
        data["trials"].append(dict(id="cash", volume=6, weights={"ease": 0}))
        output = sensitivity(evaluate(data))["trials"]
        proposal = output["test"]["proposals"]["P"]
        self.assertEqual(output["test"]["baseline"][0]["leaders"], ["A", "B"])
        self.assertEqual(output["cash"]["baseline"][0]["leaders"], ["A"])
        self.assertEqual(proposal["breakEven"]["netSavings"]["allLeaders"], [])
        self.assertEqual(proposal["breakEven"]["netSavings"]["anyLeader"], [dict(minimum=0, maximum=7)])
        self.assertEqual(proposal["breakEven"]["preferenceAdjustedSavings"]["allLeaders"],
                         [dict(minimum=0, maximum=7)])
        self.check_exhaustive(data, 12)

    def test_three_way_crossing_and_zero_capacity(self):
        data = scenario(option("A", "current", 0, 2, 9),
                        option("B", "product", 6, 0, 9),
                        option("C", "simpler", 3, 1, 9),
                        option("P", "proposal", 3, 1, 9), option("Z", "proposal", 0, 0, 0))
        result = trial(data)
        tie = at(result["baseline"], 3)
        self.assertEqual((tie["minimum"], tie["maximum"], tie["leaders"]), (3, 3, ["A", "B", "C"]))
        self.assertEqual(result["proposals"]["P"]["breakEven"]["netSavings"]["allLeaders"],
                         [dict(minimum=3, maximum=3)])
        self.assertEqual(result["proposals"]["Z"]["breakEven"]["netSavings"]["allLeaders"],
                         [dict(minimum=0, maximum=0)])
        self.check_exhaustive(data, 11)

    def test_static_failure_and_missing_values(self):
        bad = option("bad", "product", None, 0, 10)
        bad["checks"]["task"]["value"] = False
        bad["checks"]["context"] = dict(state="withdrawn", value=None, source="test")
        data = scenario(option("base", "current", 50, 1, 10), bad,
                        option("unknown", "proposal", 0, 0, None),
                        option("rating", "proposal", 5, 1, 4, rating=None), weight=1)
        result = trial(data)
        self.assertEqual(result["conditions"]["bad"]["failed"], ["task"])
        self.assertEqual(result["conditions"]["bad"]["unknown"], ["context", "cost.fixed"])
        self.assertEqual(result["conditions"]["unknown"]["unknown"], ["monthly capacity"])
        self.assertEqual(result["conditions"]["rating"]["unknown"], ["rating.ease"])
        self.assertEqual(at(result["proposals"]["rating"]["intervals"], 5)["status"], "excluded")
        self.assertEqual(at(result["proposals"]["unknown"]["intervals"], 0)["status"], "unresolved")
        self.check_exhaustive(data, 13)
        data.update(scope="evidence")
        self.assertEqual(trial(data)["baseline"][0]["selection"], "abstain")
        self.check_exhaustive(data, 13)

    def test_large_integer_boundary_and_overflow_gap(self):
        data = scenario(option("A", "current", MAX-1, 0, MAX),
                        option("B", "product", 0, 1, MAX), option("P", "proposal", 0, 1, MAX))
        result = trial(data)
        self.assertEqual(len(result["baseline"]), 3)
        self.assertEqual(at(result["baseline"], MAX-1)["leaders"], ["A", "B"])
        self.assertEqual(at(result["baseline"], MAX)["leaders"], ["A"])
        self.assertEqual(result["proposals"]["P"]["breakEven"]["netSavings"]["allLeaders"],
                         [dict(minimum=0, maximum=MAX-1)])
        data = scenario(option("base", "current", 10, 0, MAX),
                        option("costly", "product", 0, 1, MAX//2+7),
                        option("project", "proposal", 0, 0, MAX), horizon=2)
        offset = MAX//2 + 1
        result = trial(data)
        invalid = at(result["baseline"], offset)
        self.assertEqual(invalid["selection"], "out-of-range")
        self.assertEqual(invalid["overflow"], ["costly"])
        self.assertEqual(invalid["maximum"], offset+6)
        self.assertEqual(at(result["baseline"], offset+7)["leaders"], ["base"])
        self.assertEqual(result["proposals"]["project"]["reversals"], [])
        data["trials"][0]["volume"] = offset
        with self.assertRaises(DataError):
            evaluate(data)
        data = scenario(option("base", "current", 10, 0, MAX),
                        option("project", "proposal", 1, 0, 0, rating=10), weight=MAX, volume=1)
        self.assertEqual(trial(data)["baseline"][0]["overflow"], ["project"])

    def test_adjusted_savings_must_fit_in_both_directions(self):
        for sign in (1, -1):
            with self.subTest(sign=sign):
                data = scenario(option("base", "current", MAX if sign > 0 else 0, 0, MAX,
                                       rating=int(sign < 0)),
                                option("project", "proposal", MAX if sign < 0 else 0, 0, MAX,
                                       rating=int(sign > 0)))
                result = evaluate(data)["trials"]["test"]
                delta = result["hypotheticalComparisons"]["project"]["base"]
                self.assertEqual(delta["preferenceAdjustedSavings"], sign * MAX)
                for credit in (1, 2):
                    data["trials"][0]["weights"]["ease"] = credit
                    with self.assertRaises(DataError):
                        evaluate(data)

    def test_adjusted_overflow_follows_the_leaders_and_blocks_all_proposals(self):
        # At v=2 the tied leaders cost MAX-2 each. A credit of 2 on a free
        # proposal reaches MAX exactly. At v=3 the difference exceeds MAX.
        data = scenario(option("A", "current", MAX-4, 1, 4),
                        option("B", "product", MAX-4, 1, 4),
                        option("C", "product", MAX, 0, 7),
                        option("P", "proposal", 0, 0, 5, rating=1),
                        option("Q", "proposal", MAX, 0, 7), weight=2)
        out = trial(data)
        self.assertEqual(at(out["baseline"], 2)["leaders"], ["A", "B"])
        self.assertEqual(at(out["baseline"], 3)["overflow"], ["A", "B", "P"])
        self.assertEqual(at(out["baseline"], 4)["overflow"], ["A", "B", "C", "P"])
        self.assertEqual(at(out["baseline"], 5)["overflow"], ["C", "P"])
        self.assertEqual(at(out["baseline"], 6)["leaders"], ["C"])
        for name in ("P", "Q"):
            for volume in (3, 4, 5):
                row = at(out["proposals"][name]["intervals"], volume)
                self.assertEqual(row["status"], "out-of-range")
                self.assertEqual(row["comparisons"], {})
                data["trials"][0]["volume"] = volume
                with self.assertRaises(DataError):
                    evaluate(data)
        self.assertEqual(at(out["proposals"]["Q"]["intervals"], 6)["status"], "estimate")
        self.assertEqual(out["proposals"]["Q"]["reversals"], [])
        self.assertEqual(out["proposals"]["P"]["breakEven"]["netSavings"]["allLeaders"],
                         [dict(minimum=0, maximum=2)])

    def test_adjusted_savings_can_reenter_range_before_capacity(self):
        for sign in (1, -1):
            with self.subTest(sign=sign):
                # The two cost lines differ by ±(MAX + 7 - 3v).
                data = scenario(option("base", "current", MAX if sign > 0 else 0,
                                       0 if sign > 0 else 3, 8, rating=int(sign < 0)),
                                option("P", "proposal", MAX if sign < 0 else 0,
                                       0 if sign < 0 else 3, 8, rating=int(sign > 0)),
                                weight=7, volume=3)
                out = trial(data)
                self.assertEqual(out["baseline"][0],
                                 dict(minimum=0, maximum=2, selection="out-of-range",
                                      leaders=[], overflow=["P", "base"]))
                row = at(out["proposals"]["P"]["intervals"], 3)
                self.assertEqual(row["minimum"], 3)
                self.assertEqual(row["comparisons"]["base"]["preferenceAdjustedSavings"]["atMinimum"],
                                 sign * (MAX-2))
                data["trials"][0]["volume"] = 2
                with self.assertRaises(DataError):
                    evaluate(data)

    def test_input_and_output_are_detached(self):
        data = scenario(option("base", "current", 5, 0, 5))
        report = evaluate(data)
        before = encode(report)
        result = sensitivity(report)
        self.assertEqual(result["trials"]["test"]["proposals"], {})
        self.assertEqual(result["scenarioSha256"], report["sha256"])
        self.assertEqual(result, sensitivity(report))
        result["trials"]["test"]["conditions"]["base"]["unknown"].append("extra")
        result["trials"]["test"]["weights"].clear()
        self.assertEqual(encode(report), before)
        with self.assertRaises(ValueError):
            sensitivity(dict(report, model="atlas/2"))

    def test_small_random_scenarios(self):
        rng = Random(891)
        for _ in range(20):
            choices = [option(str(index), kind, rng.randrange(25), rng.randrange(9),
                              rng.randrange(17), transition=rng.randrange(30), rating=rng.randrange(11))
                       for index, kind in enumerate(("current", "product", "simpler", "adoption",
                                                      "proposal", "proposal"))]
            data = scenario(*choices, volume=rng.randrange(17), horizon=rng.randrange(1, 10),
                            weight=rng.randrange(9))
            data["trials"].append(dict(id="cash", volume=0, weights={}))
            self.check_exhaustive(data, 18)

    def check_exhaustive(self, data, maximum):
        """Check interval endpoints, internal signs and reversals against the ordinary evaluator."""
        output = sensitivity(evaluate(data))["trials"]
        for result in output.values():
            for rows in [result["baseline"], *(p["intervals"] for p in result["proposals"].values())]:
                self.assertEqual(rows[0]["minimum"], 0)
                self.assertEqual(rows[-1]["maximum"], MAX)
                self.assertTrue(all(r["minimum"] <= r["maximum"] for r in rows))
                self.assertTrue(all(l["maximum"] + 1 == r["minimum"] for l, r in zip(rows, rows[1:])))
        previous = {}
        example = copy.deepcopy(data)
        for volume in range(maximum + 1):
            for item in example["trials"]:
                item["volume"] = volume
            for trial_id, expected in evaluate(example)["trials"].items():
                result = output[trial_id]
                baseline = at(result["baseline"], volume)
                self.assertEqual(baseline["selection"], expected["selection"])
                self.assertEqual(baseline["leaders"], expected["leaders"])
                for key, comparisons in expected["hypotheticalComparisons"].items():
                    proposal = result["proposals"][key]
                    span = at(proposal["intervals"], volume)
                    status = expected["alternatives"][key]["status"]
                    if status == "eligible":
                        status = "estimate" if comparisons else "no-baseline"
                    self.assertEqual(span["status"], status)
                    self.assertEqual(span["leaders"], expected["leaders"])
                    self.assertEqual(span["comparisons"].keys(), comparisons.keys())
                    for metric in ("netSavings", "preferenceAdjustedSavings"):
                        for name, row in comparisons.items():
                            point = span["comparisons"][name][metric]
                            self.assertEqual(point["sign"], "positive" if row[metric] > 0 else
                                             "negative" if row[metric] < 0 else "zero")
                            if span["minimum"] == volume:
                                self.assertEqual(point["atMinimum"], row[metric])
                            if span["maximum"] == volume:
                                self.assertEqual(point["atMaximum"], row[metric])
                        for group, test in (("anyLeader", any), ("allLeaders", all)):
                            identity = trial_id, key, metric, group
                            ok = test(row[metric] >= 0 for row in comparisons.values()) if comparisons else None
                            windows = proposal["breakEven"][metric][group]
                            self.assertEqual(any(w["minimum"] <= volume <= w["maximum"] for w in windows), ok is True)
                            changes = [e["direction"] for e in proposal["reversals"] if e["volume"] == volume
                                       and e["metric"] == metric and e["against"] == group]
                            prev = previous.get(identity)
                            changed = ok is not None and prev is not None and prev != ok
                            self.assertEqual(changes, ["enter" if ok else "leave"] if changed else [])
                            previous[identity] = ok
