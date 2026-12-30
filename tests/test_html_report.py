"""Exercise the static renderer with synthetic scenarios and index traces."""
from copy import deepcopy
from html.parser import HTMLParser
from unittest import TestCase

from software_atlas import evaluate
from software_atlas.html_report import render


def scenario():
    domains = "capability context measurement observation software task workflow workload".split()
    rules = [dict(id=d, domain=d, question=f"Does {d} fit?") for d in domains]

    def option(key, kind, fixed, rate, transition, rating):
        state = "hypothesis" if kind == "proposal" else "assumption"
        return dict(id=key, kind=kind, fixed=fixed, perUnit=rate, transition=transition,
                    ratings={"ease": rating}, capacity=300, source="Example estimate",
                    checks={d: dict(value=True, source=f"Example {d}", state=state) for d in domains})

    return dict(format="atlas/1", id="review-case", date="2026-12-30", scope="simulation",
                unit="items", currency="USD", horizon=4, requirements=rules,
                alternatives=[option("standard", "current", 10000, 5, 0, 4),
                              option("change", "proposal", 9700, 1, 6400, 5)],
                trials=[dict(id="base", volume=200, weights={"ease": 100})])


class Audit(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, text):
        self.text.append(text)


class HtmlReportTests(TestCase):
    def test_conditional_comparison_and_costs(self):
        report = evaluate(scenario())
        original = deepcopy(report)
        page = render(report)
        self.assertEqual(report, original)
        self.assertEqual(page, render(evaluate(report["scenario"])))
        for text in [report["sha256"], "atlas/1", "review-case", "Conditional lead",
                     "Estimated impact", "$440", "$16", "$424", "$64", "−$20", "−$16",
                     "Month 6 (beyond horizon)", "At least 325 (above capacity)",
                     "hypothesis", "Example workflow", "Example estimate"]:
            self.assertIn(text, page)
        self.assertNotIn("Unknown", page)

    def test_tie_and_abstention(self):
        case = scenario()
        case["alternatives"].append(dict(deepcopy(case["alternatives"][0]), id="equal"))
        case["trials"].append(dict(id="overflow", volume=301, weights={}))
        page = render(evaluate(case))
        self.assertEqual(page.count("Tied leader"), 2)
        self.assertEqual(page.count("compared with"), 2)
        self.assertIn("No selection", page)
        self.assertIn("Monthly capacity of 300 is below the required 301", page)
        self.assertIn("The proposal is unranked", page)
        case["scope"] = "evidence"
        abstained = render(evaluate(case))
        self.assertNotIn("compared with", abstained)
        self.assertIn("no eligible existing baseline", abstained)
        self.assertIn("Ordinary assumptions leave requirements unresolved", abstained)

    def test_failure_and_gap_can_coexist(self):
        case = scenario()
        option = case["alternatives"][0]
        option.update(capacity=None, perUnit=None, transition=None, ratings={})
        option["checks"]["capability"]["value"] = False
        option["checks"]["measurement"].update(state="withdrawn", value=None)
        del option["checks"]["task"]
        page = render(evaluate(case))
        for text in ["Excluded", "Failed", "Unknown", "withdrawn", "absent",
                     "Monthly capacity", "Rating for", "Per-unit expense", "Transition expense",
                     'href="#option-1-1"', 'href="#option-1-3"', 'href="#option-1-6"']:
            self.assertIn(text, page)

    def test_thresholds_and_sustained_payback(self):
        case = scenario()
        proposal = case["alternatives"][1]
        for fixed, rate, threshold, payback in [
            (10000, 5, "All volumes", "Immediate"),
            (10001, 5, "No volume", "Never at these rates"),
            (9900, 6, "At most 100", "Never at these rates"),
            (10000, 4, "At least 0", "Immediate"),
        ]:
            with self.subTest(fixed=fixed, rate=rate):
                proposal.update(fixed=fixed, perUnit=rate, transition=0)
                page = render(evaluate(case))
                self.assertIn(threshold, page)
                self.assertIn(payback, page)

    def test_currency_and_zero(self):
        case = scenario()
        case["alternatives"][0].update(fixed=0, perUnit=0, transition=1)
        page = render(evaluate(case))
        self.assertIn("$0.01", page)
        self.assertIn("−$15.99", page)
        case["currency"] = "XYZ"
        page = render(evaluate(case))
        self.assertIn("minor units", page)
        self.assertIn("-1,599", page)
        self.assertNotIn("$", page)

    def test_text_is_data_and_navigation_is_local(self):
        case = scenario()
        payload = """</title></style><script>bad()</script><img src=x onerror="go()">'&"""
        case.update(id=payload, unit=payload)
        case["requirements"][0]["question"] = payload
        case["trials"][0].update(id=payload, weights={payload: 4})
        option = case["alternatives"][0]
        option.update(id=payload, source=payload, ratings={payload: 10})
        option["checks"]["context"]["source"] = payload
        option["checks"]["software"] = dict(state="index", package=payload, dataset=payload,
                                              edition="1.0.0", digest="a" * 64, operation=payload,
                                              inputs={"id": payload})
        report = evaluate(case)
        # The host may return unqualified text alongside a Boolean result.
        report["checks"][payload]["sources"]["software"].update(
            state="unqualified", result={"value": True, "message": payload})
        report["limitations"].append(payload)
        page = render(report)
        parsed = Audit(page)
        self.assertNotIn(payload, page)
        self.assertIn(payload, parsed.text)
        self.assertIn("unqualified", page)
        self.assertIn("a" * 64, page)
        self.assertIn("No selection", page)
        ids = [attrs["id"] for _, attrs in parsed.tags if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for tag, attrs in parsed.tags:
            self.assertNotIn(tag, {"script", "base", "img", "link", "iframe", "object", "form"})
            self.assertFalse(any(k.startswith("on") or k == "src" for k in attrs))
            if "href" in attrs:
                self.assertTrue(attrs["href"].startswith("#"))
                self.assertIn(attrs["href"][1:], ids)
