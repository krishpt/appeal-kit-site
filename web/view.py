"""Display helpers for the website templates. Pure functions of the evidence dict from packet.evidence(): every number
shown comes from that dict, nothing is recomputed differently. The CSP forbids inline styles, so geometry is returned
as plain numbers for SVG attributes."""

from __future__ import annotations

from appealkit import packet

POSITION_SHORT = {"above_range": "Above the comps", "within_range": "In line with the comps",
                  "below_range": "Below the comps", "not_enough_data": "Not enough sales"}
ADJ = [("time", "Market time"), ("land", "Land"), ("size", "Size"), ("age", "Age"), ("quality", "Quality")]


def steps() -> list[str]:
    """Wake's filing steps for the web page (the exhibit-attachment wording belongs to the PDF)."""
    return [s.format(attach="") for s in packet.FILING]


def strength(e: dict) -> tuple[str, str]:
    """'GOOD: all sales are...' -> ('GOOD', 'all sales are...'); 'WEAK, because x.' -> ('WEAK', 'because x.')."""
    text = e["strength"]
    for label in ("GOOD", "WEAK"):
        if text.startswith(label):
            return label, text[len(label):].lstrip(":, ").strip()
    return "", text


def compare(e: dict) -> dict:
    """The median adjusted comparable price against the county value: amount and percent, signed (negative = comps lower)."""
    s, a = e["summary"], e["assessed"]
    diff = s["median"] - a
    return {"median": s["median"], "diff": diff, "pct": diff / a if a else 0.0, "side": "lower" if diff < 0 else "higher"}


def gauge(e: dict) -> dict:
    """Positions in percent of the bar for the lowest..highest band, each comp and the county value."""
    s, a = e["summary"], e["assessed"]
    lo, hi = min(s["lowest"], a), max(s["highest"], a)
    pad = (hi - lo) * 0.1 or max(a * 0.05, 1)
    lo, hi = lo - pad, hi + pad
    pos = lambda v: round(100 * (v - lo) / (hi - lo), 2)  # noqa: E731
    return {"band_x": pos(s["lowest"]), "band_w": round(pos(s["highest"]) - pos(s["lowest"]), 2),
            "county": pos(a), "median": pos(s["median"]), "comps": [pos(c["adjusted"]) for c in e["comps"]],
            "label_x": min(max(pos(a), 14), 86)}


def dots(e: dict, half: float = 90.0) -> dict:
    """Comparable sales around the home (at 0,0) in an SVG box from -half..half, scaled to the farthest sale."""
    pts = [(c["dx_mi"], c["dy_mi"], i + 1) for i, c in enumerate(e["comps"]) if c.get("dx_mi") is not None]
    if not pts:
        return {"points": [], "radius_mi": None}
    far = max((x * x + y * y) ** 0.5 for x, y, _ in pts) or 0.1  # outer ring = farthest sale
    k = (half - 12) / far  # ring r=78 in the template
    return {"points": [(round(x * k, 1), round(-y * k, 1), n) for x, y, n in pts], "radius_mi": far}


def adjustments(c: dict) -> list[tuple[str, float]]:
    return [(label, c[key]) for key, label in ADJ if c.get(key)]
