"""Academic period of each post (class period or break), from the breaks recorded in
configs/calendar_periods.json.

The breaks were inferred from the page's own posts; each carries an evidence grade (documented,
approximate, assumed) and its evidence posts with their posting times. The loader stops if an
evidence post id no longer matches its recorded date.

Usage:
    from calendar_periods import academic_period
"""

import json

import pandas as pd

from data import ROOT

CONFIG = ROOT / "configs" / "calendar_periods.json"
GRADES = ["documented", "approximate", "assumed"]


def load_breaks(posts=None):
    """The breaks as a table; with posts given, confirms that evidence post ids match their dates."""
    breaks = json.loads(CONFIG.read_text(encoding="utf-8"))["breaks"]
    table = pd.DataFrame(breaks)
    table["start"] = pd.to_datetime(table["start"])
    table["end"] = pd.to_datetime(table["end"])
    if not table["evidence"].isin(GRADES).all():
        raise ValueError(f"evidence must be one of {GRADES}")
    if not ((table["start"] <= table["end"]).all() and (table["start"].iloc[1:].values > table["end"].iloc[:-1].values).all()):
        raise ValueError("breaks must be ordered and must not overlap")
    if posts is not None:
        dates = posts.set_index("post_id")["posted_at"].dt.strftime("%Y-%m-%d")
        wrong = [(b["name"], pid) for b in breaks for pid, day in b["posts"] if dates.get(pid) != day]
        if wrong:
            raise ValueError(f"{CONFIG.name}: evidence posts do not match their dates: {wrong}")
    return table


def academic_period(posted_at, breaks):
    """For each posting time: 'break' or 'class', and the evidence grade of the break (or None)."""
    day = posted_at.dt.normalize()
    period = pd.Series("class", index=posted_at.index)
    grade = pd.Series(None, index=posted_at.index, dtype="object")
    for _, b in breaks.iterrows():
        inside = (day >= b["start"]) & (day <= b["end"])
        period[inside] = "break"
        grade[inside] = b["evidence"]
    return period, grade
