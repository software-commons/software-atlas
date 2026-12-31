"""Render a local, script-free report from the Atlas evaluation model."""
from html import escape
import json
import re

from .sensitivity import sensitivity


_CSS = """
:root{color-scheme:light;--ink:#162e31;--muted:#475f62;--line:#cbd7d4;--accent:#006652;
 --soft:#e5f3ed;--warn:#804200;--fail:#913629}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#fbfcfa;color:var(--ink);font:1rem/1.52 "Segoe UI",Arial,sans-serif;
 overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
main,header,footer{width:min(68rem,91%);margin:auto}
header{padding:2rem 0 1.1rem;border-top:.35rem solid var(--accent)}
footer{padding:2rem 0 4rem}
h1,h2,h3,h4,p,dl,ul{margin:0}
h1,h2{font-family:Georgia,"Times New Roman",serif;font-weight:400;line-height:1.13;
 letter-spacing:-.028em;text-wrap:balance}
h1{font-size:clamp(2.1rem,5vw,3.9rem);margin:1.5rem 0 .65rem}
h2{font-size:clamp(1.75rem,3.6vw,2.45rem);margin:.35rem 0 .8rem}
h3{font-size:1.17rem;line-height:1.35;font-weight:650;margin:1.35rem 0 .55rem}
h4{font-size:1rem;margin-bottom:.5rem}
ul{padding-left:1.2rem}
.line,.meta{display:flex;align-items:baseline;justify-content:space-between;gap:.6rem 1rem;flex-wrap:wrap}
.meta{justify-content:flex-start;color:var(--muted)}
.eyebrow,.mark{font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:.76rem;color:var(--accent)}
.mark{font-size:.9rem;letter-spacing:.14em}
.muted,small,dt,.note{color:var(--muted);font-size:.92rem}
.note{margin:.65rem 0;max-width:88ch}
small{display:block}
a{color:#005f56;text-decoration-thickness:.07em;text-underline-offset:.19em}
a:hover{text-decoration-thickness:.15em}
:focus-visible{outline:3px solid #9f5200;outline-offset:3px}
:target{scroll-margin-top:1rem}
section,footer{margin-top:2.7rem;padding-top:1.3rem;border-top:2px solid var(--ink)}
.overview{margin-top:.7rem;padding:1.15rem 1.45rem;background:#f0f5f2;border-top:0}
.overview h2{font:650 1.13rem/1.35 "Segoe UI",Arial,sans-serif;letter-spacing:normal;margin:0}
.overview table{margin:.4rem 0}
table{border-collapse:collapse;width:100%;table-layout:fixed;text-align:left;font-size:.95rem;margin:1rem 0}
th,td{vertical-align:top;padding:.72rem .6rem;border-bottom:1px solid var(--line)}
thead th{color:var(--muted);font-size:.84rem;font-weight:600;vertical-align:bottom}
tbody th{font-weight:650}
tr:target{outline:2px solid var(--accent);outline-offset:-2px}
.figures td,.figures thead th:not(:first-child),.number{text-align:right}
.figures th:first-child,.checks th:first-child{width:33%}
.checks th:nth-child(2){width:23%}
.best{background:var(--soft)}
.good{color:var(--accent);font-weight:650}
.failed{color:var(--fail);font-weight:650}
.unknown{color:var(--warn);font-weight:650}
.intro{padding:.2rem 0 .65rem;font-size:1.13rem}
.mobile{display:none}
.issues{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:.4rem 1.2rem;
 padding:.8rem .6rem;border-bottom:1px solid var(--line)}
.issues p+p{margin-top:.35rem}
.comparison{border-left:.22rem solid var(--accent);padding:.25rem 1.1rem;background:#f0f5f2;margin:1rem 0}
.volume-chart{border:1px solid var(--line);padding:1rem 1.15rem;margin:1rem 0 .35rem;
 display:grid;grid-template-columns:minmax(7.5rem,auto) 1fr;align-items:center;gap:.75rem 1rem;
 background:white;break-inside:avoid;font-size:.92rem;font-variant-numeric:tabular-nums}
.volume-axis{grid-column:1/-1;display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem}
.bands{display:flex;height:1.2rem;overflow:hidden;border-radius:.25rem;background:#e3e8e7}
.band-key{grid-column:1/-1;display:flex;gap:.4rem;align-items:center;flex-wrap:wrap;margin-top:.35rem;
 font-size:.84rem;color:var(--muted)}
.band-key span{width:.85rem;height:.85rem;border-radius:2px;margin-left:.5rem}
.band-key span:first-child{margin-left:0}
.band-all{background:#006652}
.band-some{background:repeating-linear-gradient(135deg,#e8ad45 0 4px,#fae2af 4px 7px)}
.band-none{background:#c7d3d5}
.band-gap{background:repeating-linear-gradient(45deg,#fff 0 3px,#79858c 3px 4px)}
.partial{border-left:4px solid #c68520;background:#fff5df;padding:.85rem 1rem}
@media(max-width:38rem){.volume-chart{grid-template-columns:1fr;gap:.55rem;padding:.8rem}
 .band-key{display:grid;grid-template-columns:auto 1fr auto 1fr}.band-key span{margin-left:0}}
.comparison h4{margin-top:.65rem}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.7rem 1.1rem;margin:.75rem 0}
dd{margin:0;font-weight:600}
.comparison dd{font:1.32rem/1.35 Georgia,serif;font-variant-numeric:tabular-nums}
article{margin:1.6rem 0 2rem;padding-top:.7rem;border-top:1px solid var(--line)}
article h3{margin:.25rem 0 .5rem}
code,pre{font: .86rem/1.5 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
pre{padding:.5rem;background:#fff;border:1px solid var(--line)}
summary{cursor:pointer;text-decoration:underline;text-underline-offset:.2em;color:var(--accent)}
details{margin-top:.4rem}
.back{display:block;margin-top:1rem;font-size:.92rem}
@media screen and (max-width:52rem){
 .overview{padding:.9rem}
 .stats{grid-template-columns:repeat(2,minmax(0,1fr))}
 .issues{grid-template-columns:1fr}
 table,tbody,tr,td,tbody th{display:block;width:100%!important}
 thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
 tr{border-bottom:1px solid var(--line);padding:.65rem 0}
 tbody th,td{border:0;padding:.19rem .42rem}
 td,.figures td,td.number{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);
  text-align:right;align-items:start;gap:.35rem}
 .checks td{display:block;text-align:left}
 .mobile{display:block;font-size:.86rem;color:var(--muted);text-align:left}
 .checks .mobile{display:none}
 .comparison{padding:.25rem .78rem}
 .comparison dd{font-size:1.1rem}
 section{margin-top:1.9rem}
}
@media print{
 @page{margin:14mm}
 body{background:white;color:#111;font-size:10pt}
 main,header,footer{width:100%}
 header,section,footer,article{margin-top:1rem;padding-top:.6rem}
 header{margin-top:0}
 h1{font-size:25pt}h2{font-size:19pt}
 table,small,dt,.note,pre,.muted{font-size:9pt}
 th,td{padding:.35rem}
 a{color:inherit;text-decoration:none}
 .back,nav{display:none}
 h1,h2,h3,h4,thead,caption{break-after:avoid}
 tr,.comparison,.issues,.stats{break-inside:avoid}
 details::details-content{display:block;content-visibility:visible}
 details>pre{display:block!important}
}
"""


def _text(value):
    return "<bdi>" + escape(str(value), quote=True) + "</bdi>"


def _num(value):
    return "Unknown" if value is None else f"{value:,d}"


def _money(value, currency):
    if value is None:
        return "Unknown"
    if currency != "USD":
        return _num(value)
    dollars, cents = divmod(abs(value), 100)
    amount = f"${dollars:,}" + (f".{cents:02d}" if cents else "")
    return ("−" if value < 0 else "") + amount


def _stats(pairs):
    rows = "".join(f"<div><dt>{title}</dt><dd>{value}</dd></div>" for title, value in pairs)
    return '<dl class="stats">' + rows + "</dl>"


def _table(title, columns, rows, css=""):
    """The first cell of each row is its accessible row heading."""
    head = "".join(f'<th scope="col">{name}</th>' for name in columns)
    body = []
    for anchor, style, values in rows:
        attr = f' id="{anchor}"' if anchor else ""
        cells = [f'<th scope="row">{values[0]}</th>']
        for label, value in zip(columns[1:], values[1:], strict=True):
            cells.append(f'<td><span class="mobile" aria-hidden="true">{label}</span>'
                         f'<div>{value}</div></td>')
        body.append(f'<tr{attr} class="{style}">' + "".join(cells) + "</tr>")
    return (f'<table aria-label="{title}" class="{css}"><thead><tr>{head}</tr></thead>'
            '<tbody>' + "".join(body) + '</tbody></table>')


_KIND = {"current": "Current approach", "simpler": "Simpler process", "product": "Product",
         "combination": "Combination", "adoption": "Adoption change", "proposal": "Proposal"}
_STATUS = {"conditional": "Conditional lead", "tie": "Tie", "abstain": "No selection"}


def _source(trace):
    state = _text(trace["state"])
    if "request" in trace:
        req = trace["request"]
        data = json.dumps(trace, indent=2, sort_keys=True, ensure_ascii=False)
        mapping = trace.get("interpretation", {})
        detail = ""
        if "result" in trace:
            raw = trace["result"]["value"]
            outcome = "Unknown" if raw is None else str(raw)
            detail += f'<small>Returned {_text(outcome)} · {_text(mapping.get("meaning", "unmapped"))}</small>'
        if mapping.get("gaps"):
            detail += '<small class="unknown">Withheld · ' + ", ".join(map(_text, mapping["gaps"])) + '</small>'
        if mapping.get("rule"):
            detail += '<small>' + _text(mapping["rule"]["reason"]) + '</small>'
        return (f'{state} · {_text(req["dataset"])} {_text(req["edition"])}'
                f'<small>Operation {_text(req["operation"])}</small>{detail}'
                f'<details><summary>Index request and available response</summary>'
                f'<pre>{escape(data)}</pre></details>')
    value = trace.get("value")
    if value is not None:
        state += " · " + ("Yes" if value else "No")
    origin = trace.get("source")
    return state + ("<small>" + _text(origin) + "</small>" if origin else "")


def _comparison(name, base, delta, money, horizon, unit):
    boundary = delta["costBreakEvenVolume"]
    capacity = delta["commonCapacity"]
    payback = delta["sustainedPaybackMonths"]
    if payback is None:
        months = "Never at these rates"
    elif payback == 0:
        months = "Immediate"
    else:
        months = "Month " + _num(payback)
        if payback > horizon:
            months += " (beyond horizon)"
    if "minimum" in boundary:
        interval = "At least " + _num(boundary["minimum"])
        if boundary["minimum"] > capacity:
            interval += " (above capacity)"
    elif "maximum" in boundary:
        interval = "At most " + _num(boundary["maximum"])
    elif "all" in boundary:
        interval = "All volumes"
    else:
        interval = "No volume"
    amounts = _stats([
        ("Net savings", money(delta["netSavings"])),
        ("Monthly savings", money(delta["monthlySavings"])),
        ("Extra transition cost", money(delta["extraTransition"])),
        ("Preference-adjusted savings", money(delta["preferenceAdjustedSavings"])),
        ("Sustained payback", months),
        ("Common monthly capacity", _num(capacity)),
    ])
    return (f'<div class="comparison"><h4>{_text(name)} compared with {_text(base)}</h4>'
            f'{amounts}<p>Monthly volume for cost break-even ({unit}) · <strong>{interval}</strong></p>'
            '<p class="note">The cost threshold assumes unchanged terms. Check capacity, requirements '
            'and the leading alternative again at any new volume.</p></div>')


def _reason_entries(option, row, checks, trial, names, anchor):
    parts = []
    for key, title, css in (("failed", "Failed", "failed"), ("unknown", "Unknown", "unknown")):
        if not row[key]:
            continue
        issues = []
        # Trial-specific checks follow the requirement checks. Their names can overlap.
        for i, label in enumerate(row[key]):
            if i < len(checks[key]):
                number, question = names[label]
                issues.append(f'<a href="#{anchor}-{number}">{_text(question)}</a>')
            elif label == "monthly capacity":
                issues.append("Monthly capacity" if key == "unknown" else
                              f'Monthly capacity of {_num(option["capacity"])} is below '
                              f'the required {_num(trial["volume"])}')
            elif label.startswith("rating."):
                issues.append("Rating for " + _text(label[7:]))
            else:
                issues.append({"cost.fixed": "Fixed monthly expense", "cost.transition": "Transition expense",
                               "cost.perUnit": "Per-unit expense"}.get(label, _text(label)))
        parts.append(f'<p><span class="{css}">{title}</span> · ' + " · ".join(issues) + "</p>")
    return "".join(parts)


def _volume_detail(projection, volume, bounds, money):
    """Use the exact inclusive spans from sensitivity, including single-volume ties."""
    spans = projection["intervals"]
    end = max(row["maximum"] for row in spans if row["status"] == "estimate")
    metrics = [("Cash", "netSavings"), ("After preferences", "preferenceAdjustedSavings")]

    def lane(label, metric):
        parts = []
        for row in spans:
            if row["minimum"] > end:
                break
            values = [c[metric]["atMinimum"] for c in row["comparisons"].values()]
            count = sum(value >= 0 for value in values)
            state = ("gap" if not values else "all" if count == len(values)
                     else "some" if count else "none")
            size = row["maximum"] - row["minimum"] + 1
            if parts and parts[-1][0] == state:
                parts[-1][1] += size
            else:
                parts.append([state, size])
        segments = "".join(f'<span class="band-{state}" style="flex:{size} 0 0"></span>'
                           for state, size in parts)
        return f'<div>{label}</div><div class="bands">{segments}</div>'

    def amount(delta):
        left, right = delta["atMinimum"], delta["atMaximum"]
        return money(left) if left == right else f"{money(left)} to {money(right)}"

    unavailable = {"excluded": "Excluded", "unresolved": "Unresolved",
                   "out-of-range": "Outside numeric range", "no-baseline": "No eligible baseline"}
    rows, split = [], []
    for row in spans:
        label = bounds(row)
        if row["minimum"] <= volume <= row["maximum"]:
            label += "<small>Includes trial volume</small>"
        if row["status"] != "estimate":
            rows.append(("", "", [label, unavailable[row["status"]], "—", "—"]))
            continue
        for key, comparison in row["comparisons"].items():
            rows.append(("", "", [label, _text(key), *(amount(comparison[m]) for _, m in metrics)]))
        flags = [c["netSavings"]["atMinimum"] >= 0 for c in row["comparisons"].values()]
        if any(flags) and not all(flags):
            split.append(bounds(row))

    warning = ""
    if split:
        warning = ('<p class="partial"><strong>Cash savings depend on the tie.</strong> '
                   'The proposal covers its cost against some leading choices and falls short '
                   'against others at these monthly volumes. ' + ", ".join(split) + '.</p>')
    lanes = "".join(lane(label, key) for label, key in metrics)
    return (warning + '<div class="volume-chart" aria-hidden="true">'
            f'<div class="volume-axis"><strong>Break-even by monthly volume</strong><span>0 through {_num(end)}</span></div>'
            + lanes + '<div class="band-key"><span class="band-all"></span>All leaders'
            '<span class="band-some"></span>Some leaders<span class="band-none"></span>None'
            '<span class="band-gap"></span>No comparison</div></div>'
            '<p class="note">The bars end at the last comparable volume. Narrow intervals may be '
            'too small to see. Check exact limits below.</p>'
            '<details><summary>Inspect savings against each leader</summary>'
            '<p class="note">Each row shows savings over the full horizon at the first and last '
            'monthly volumes in the interval. One amount means the endpoints agree. Negative amounts '
            'indicate a higher cost on that measure. A dash indicates no estimate.</p>'
            + _table("Proposal savings by monthly volume",
                     ["Monthly volume", "Leader or reason", "Cash", "After preferences"], rows)
            + '</details>')


def _intervals(analysis, name, money):
    """Intervals change as incumbents, constraints and ties change."""
    def bounds(row):
        low, high = row["minimum"], row["maximum"]
        return _num(low) if low == high else f"{_num(low)}–{_num(high)}"

    def windows(metric):
        spans = analysis["proposals"][name]["breakEven"][metric]["allLeaders"]
        return ", ".join(map(bounds, spans)) or "No demonstrated range"

    amounts = _stats([("Cash break-even", windows("netSavings")),
                      ("Preference-adjusted break-even", windows("preferenceAdjustedSavings"))])
    rows = [("", "", [bounds(row), " · ".join(map(_text, row["leaders"])) or "None",
                     _text(row["selection"])]) for row in analysis["baseline"]]
    return ('<h4>Monthly volumes that cover the investment</h4>' + amounts +
            '<p class="note">Savings must reach zero or more against every leading existing option. '
            'Both endpoints are included. The leader can change with volume. Prices, ratings and '
              'evidence are held fixed. Other volumes are hypothetical and require fresh review.</p>'
            + _volume_detail(analysis["proposals"][name], analysis["volume"], bounds, money)
            + '<details><summary>See how the existing leaders change</summary>' +
            _table("Existing leaders by monthly volume", ["Monthly volume", "Leaders", "Outcome"], rows)
            + '</details>')


def render(report):
    """Produce a deterministic, self-contained HTML document for evaluate(scenario)."""
    s = report["scenario"]
    currency = s["currency"]
    unit = _text(s["unit"])
    horizon = s["horizon"]
    term = _num(horizon) + (" month" if horizon == 1 else " months")
    title = s["id"]
    if re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)+", title):
        title = title.replace("-", " ").capitalize()
    choices = {o["id"]: (i, o) for i, o in enumerate(s["alternatives"], 1)}
    names = {r["id"]: (j, r["question"]) for j, r in enumerate(s["requirements"], 1)}
    trials = [(t, report["trials"][t["id"]]) for t in s["trials"]]
    analysis = sensitivity(report)["trials"] if any(t["hypotheticalComparisons"] for _, t in trials) else {}

    def money(value):
        return _money(value, currency)

    def option_name(key):
        i, o = choices[key]
        return f'<a href="#option-{i}">{_text(key)}</a><small>{_KIND[o["kind"]]}</small>'

    mode = "Simulation" if report["scope"] == "simulation" else "Evidence mode"
    scope = ("The ranking depends on supplied assumptions. Verify them before acting."
             if report["scope"] == "simulation" else
             "Ordinary assumptions leave requirements unresolved. Proposed features remain hypothetical.")
    units = "Costs in USD" if currency == "USD" else _text(currency) + " · minor units"
    page = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        f'<title>{escape(title)} · Software Atlas</title><style>{_CSS}</style></head>',
        '<body><header id="top"><div class="line"><span class="mark">Software Atlas</span>',
        f'<span class="muted">Scenario date · {_text(s["date"])}</span></div>',
        f'<h1>{_text(title)}</h1><div class="meta"><strong>{mode}</strong>'
        f'<span>{term}</span><span>{units}</span><span>Volume unit · {unit}</span></div></header>',
        '<main><section class="overview"><div class="line"><h2>Trial outcomes</h2>'
        '<nav aria-label="Report sections"><a href="#inputs">Inputs and checks</a> · '
        '<a href="#scope">Scope and identity</a></nav></div>',
    ]
    summary = []
    for i, (trial, result) in enumerate(trials, 1):
        leaders = result["leaders"]
        value = money(result["alternatives"][leaders[0]]["adjustedCost"]) if leaders else "Unranked"
        summary.append(("", "", [
            f'<a href="#trial-{i}">{_text(trial["id"])}</a>',
            _num(trial["volume"]), _STATUS[result["selection"]],
            " · ".join(map(_text, leaders)) or "No eligible baseline", f"<strong>{value}</strong>",
        ]))
    page.append(_table("Trial outcomes", ["Trial", "Monthly volume", "Outcome", "Existing leaders",
                                         "Ranking cost"], summary))
    page.append(f'<p class="note">{scope} Only eligible existing options compete for the lowest '
                'ranking cost. Proposals appear separately.</p></section>')
    for i, (trial, result) in enumerate(trials, 1):
        leaders = result["leaders"]
        alternatives = result["alternatives"]
        status = _STATUS[result["selection"]]
        leader_text = " · ".join(map(_text, leaders)) or "No existing option could be ranked"
        weights = ", ".join(_text(k) + " " + money(v) for k, v in sorted(trial["weights"].items()))
        page.append(f'<section id="trial-{i}"><div class="line"><span class="eyebrow">Trial {i:02d}</span>'
                    f'<span class="muted">Monthly volume · {_num(trial["volume"])}</span></div>'
                    f'<h2>{_text(trial["id"])}</h2><p class="intro">{status} · <strong>{leader_text}</strong></p>'
                    f'<p class="note">Monthly weight per rating point · {weights or "No preferences"}</p>')
        eligible, issues, proposals = [], [], []
        for key, row in alternatives.items():
            if row["status"] != "eligible":
                j, option = choices[key]
                reasons = _reason_entries(option, row, report["checks"][key], trial, names, f"option-{j}")
                label = "Excluded" if row["status"] == "excluded" else "Unresolved"
                issues.append(f'<div class="issues"><div><strong>{label}</strong> · {option_name(key)}</div>'
                              f'<div>{reasons}</div></div>')
            elif row["kind"] == "proposal":
                proposals.append(key)
            else:
                eligible.append(key)
        eligible.sort(key=lambda k: (alternatives[k]["adjustedCost"], k))

        def costs(keys, heading):
            rows = []
            for key in keys:
                row = alternatives[key]
                label = option_name(key)
                if key in leaders:
                    label += '<small class="good">' + ("Tied leader" if len(leaders) > 1 else "Leader") + "</small>"
                cells = [money(row[c]) for c in ("monthly", "transition", "total", "preferenceCredit")]
                rows.append(("", "best" if key in leaders else "",
                             [label, *cells, "<strong>" + money(row["adjustedCost"]) + "</strong>"]))
            page.append("<h3>" + heading + "</h3>" + _table(heading, [
                "Alternative", "Monthly", "Transition", "Total cost", "Preference credit", "Ranking cost",
            ], rows, "figures"))

        if eligible:
            costs(eligible, "Eligible existing options")
        if proposals:
            costs(proposals, "Hypothetical proposals")
        if eligible or proposals:
            page.append(f'<p class="note">Total cost covers {term} plus the one-time transition. '
                        'Ranking cost subtracts the preference credit. That credit reflects priorities '
                        'and does not reduce the bill.</p>')
        for name, comparisons in result["hypotheticalComparisons"].items():
            if comparisons:
                page.append("<h3>Estimated impact of " + _text(name) + "</h3>"
                            '<p class="note">Positive savings favor the proposal. Net savings include '
                            'transition costs. Payback assumes the monthly rates continue.</p>')
                for base, delta in sorted(comparisons.items()):
                    page.append(_comparison(name, base, delta, money, horizon, unit))
            else:
                reason = ("The proposal is unranked." if name not in proposals else
                          "There is no eligible existing baseline.")
                page.append(f'<p>No comparison for {_text(name)}. {reason}</p>')
            projected = analysis[trial["id"]]["proposals"][name]
            if comparisons or any(row["status"] == "estimate" for row in projected["intervals"]):
                if not comparisons:
                    page.append('<h3>Other volumes for ' + _text(name) + '</h3>')
                page.append(_intervals(analysis[trial["id"]], name, money))
        if issues:
            page.append("<h3>Why some options are unranked</h3>"
                        '<p class="note">A failed requirement excludes an option. A gap leaves the '
                        'answer open. Both can occur together.</p>' + "".join(issues))
        page.append('<a class="back" href="#top">Back to trial outcomes</a></section>')

    page.append('<section id="inputs"><h2>Inputs and checks</h2>'
                '<p>These inputs apply across trials. Each trial checks volume, available costs '
                'and the ratings it needs. Ratings run from zero to ten.</p>'
                '<p class="note">Multiply each rating by its monthly weight, add the amounts '
                'and multiply by the number of months to get the preference credit.</p>')
    for name, (i, option) in choices.items():
        checks = report["checks"][name]
        page.append(f'<article id="option-{i}"><div class="eyebrow">{_KIND[option["kind"]]}</div>'
                    f'<h3>{_text(name)}</h3><p>Estimate source · {_text(option["source"])}</p>')
        page.append(_stats([
            ("Fixed per month", money(option["fixed"])), ("Per unit", money(option["perUnit"])),
            ("Transition", money(option["transition"])), ("Monthly capacity", _num(option["capacity"])),
            *[("Rating · " + _text(k), _num(v)) for k, v in sorted(option["ratings"].items())],
        ]))
        rows = []
        for j, req in enumerate(s["requirements"], 1):
            key = req["id"]
            if key in checks["failed"]:
                status = '<span class="failed">Failed</span>'
            elif key in checks["passed"]:
                status = '<span class="good">Pass</span>'
            else:
                status = '<span class="unknown">Unknown</span>'
            label = _text(req["question"]) + f'<small>{_text(req["domain"])} · {_text(key)}</small>'
            rows.append((f"option-{i}-{j}", "", [label, status, _source(checks["sources"][key])]))
        page.append(_table("Requirement checks", ["Requirement", "Outcome", "Basis and source"], rows, "checks"))
        page.append('<a class="back" href="#top">Back to trial outcomes</a></article>')
    page.append('</section></main><footer id="scope"><h2>Scope and identity</h2><ul>')
    page.extend("<li>" + _text(item) + "</li>" for item in report["limitations"])
    if "mapping_sha256" in report:
        page.append('<li>Mapping SHA-256 · <code>' + _text(report["mapping_sha256"]) + '</code></li>')
    if "evaluated_at" in report:
        page.append('<li>Decision time · ' + _text(report["evaluated_at"]) + '</li>')
    page.append(f'</ul><p class="note">Scenario ID · {_text(s["id"])}<br>Model · {_text(report["model"])}'
                f'<br>Scenario SHA-256 · <code>{_text(report["sha256"])}</code></p>'
                '<p class="note">The digest identifies the scenario only. Keep the original result '
                'and any referenced packages for replay.</p></footer></body></html>')
    return "\n".join(page)
