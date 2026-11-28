"""Satellite indicators and suggested checks.

Every item is an INDICATOR (a pattern in the satellite numbers). None of them is a diagnosis.
The text keys are translated in i18n; the numbers are passed as parameters.
"""
from .observations import change_stats, quadrant_low_share


def indicators(cur, prev, last_year, cur_bundle=None, prev_bundle=None):
    """List of dicts: {'key', 'level', 'params'} for the observation 'cur' (a summary dict)."""
    found = []
    n = cur["ndvi"]
    if prev and prev.get("ndvi"):
        d = n["mean"] - prev["ndvi"]["mean"]
        if d <= -0.05:
            found.append({"key": "ind_decline", "level": "high" if d <= -0.10 else "moderate",
                          "params": {"d": f"{d:+.2f}"}, "rec": "rec_decline"})
    if cur_bundle is not None and prev_bundle is not None:
        ch = change_stats(cur_bundle, prev_bundle)
        if ch and ch["share_drop"] >= 10:
            lvl = "high" if ch["share_drop"] >= 25 else "moderate"
            found.append({"key": "ind_decline_area", "level": lvl,
                          "params": {"p": f"{ch['share_drop']:.0f}"}, "rec": "rec_decline"})
    low_share = n["dist"]["very_low"] + n["dist"]["low"]
    if low_share >= 30:
        found.append({"key": "ind_stress", "level": "high" if low_share >= 50 else "moderate",
                      "params": {"p": f"{low_share:.0f}"}, "rec": "rec_stress"})
    if n["std"] >= 0.12:
        found.append({"key": "ind_uneven", "level": "high" if n["std"] >= 0.18 else "moderate",
                      "params": {"s": f"{n['std']:.2f}"}, "rec": "rec_uneven"})
    if last_year and last_year.get("ndvi"):
        d = n["mean"] - last_year["ndvi"]["mean"]
        if d <= -0.08:
            found.append({"key": "ind_last_year", "level": "moderate",
                          "params": {"d": f"{d:+.2f}"}, "rec": "rec_last_year"})
    return found


def zone_hint(cur_bundle):
    """The quadrant with the largest share of low-NDVI pixels, if that share is meaningful."""
    ranked = quadrant_low_share(cur_bundle["valid"], cur_bundle["ndvi_arr"])
    top, share = ranked[0]
    return (top, share) if share >= 20 else (None, share)
