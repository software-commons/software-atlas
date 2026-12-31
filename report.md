# Read the local HTML report

```sh
software-atlas examples/improvement.json --format html --output comparison.html
```

Open the saved HTML file in a browser. It works offline without scripts.
Select a trial name to inspect its costs. Select an alternative or an unmet
requirement to see its estimate, ratings, checks and sources. Expand an
index request to inspect the recorded inputs and any returned response.
The report may contain private scenario and evidence data. Keep it local.

The overview retains every tied leader. An excluded alternative has a
failed check. An unresolved alternative has missing information. Both
problems can affect the same alternative. If no existing option can be
ranked, Atlas gives no selection.

The report shows USD cents as dollars. For other currencies it displays
the supplied minor units. Ranking costs include the preference credit.
Use total costs for actual expense estimates. Each eligible proposal is
compared separately with every leading existing option. Check capacity
and other requirements again at the calculated break-even volume.

## Which existing option sets the threshold?

For each proposal with a comparison, read the two horizontal bars from
zero through the last comparable monthly volume. Each band shows whether
the proposal covers its cost against all, some or none of the leading
options. A gap means no comparison is available. The lower bar includes
preference credits. A tie on ranking cost can hide a difference in cash.

Open **Inspect savings against each leader** to see each tied option
separately. The table gives exact inclusive endpoints, including intervals
only one unit wide and volumes beyond the final estimate. Read the
amounts in order of increasing volume. Negative savings indicate a higher
cost on that measure. Preference credits have no effect on cash expense.
The original trial volume is marked. Other volumes keep the evidence,
prices and preferences fixed and need fresh review before use.

From Python, call the renderer with the complete evaluation result.

```python
from pathlib import Path
from software_atlas.html_report import render

with Path("comparison.html").open("x", encoding="utf-8") as stream:
    stream.write(render(report))
```

The report also shows [break-even windows](sensitivity.md). Expand the
leader table to see when a change in volume changes the comparison.
For index checks, read the returned value alongside the proposed meaning
and the reasons any decision was withheld. A positive interpretation alone
leaves an unapproved check unresolved.

The scenario and mapping digests identify the inputs. Keep the JSON report,
mapping, reader version, decision records and referenced releases for replay.
