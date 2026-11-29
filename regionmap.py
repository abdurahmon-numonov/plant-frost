"""Clickable map of Uzbekistan's 13 regions, used on the Explore page.

Outlines: assets/uz_regions.geojson (Natural Earth, public domain; rebuild it with make_region_map.py).
The map is an inline SVG drawn by a small st.components.v2 component (needs Streamlit 1.51 or newer).
Python sends the shapes, colours and texts; the browser draws them; a click on a region (or Enter on a
region reached with the Tab key) sends the English region key back to Python. No map tiles, no internet.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import streamlit as st

from i18n import region_name

GEOJSON = Path(__file__).resolve().parent / "assets" / "uz_regions.geojson"
WIDTH = 1000   # SVG units. The map scales to the width of its container.
PAD = 6

# Regions too small or too crowded to label on a phone screen. Their labels hide below 600 px; the tooltip still names them.
SMALL = {"Tashkent", "Syrdarya", "Namangan", "Andijan", "Fergana", "Khorezm", "Jizzakh", "Samarkand"}

# Fill colour = per cent of a typical crop's water need that rain covers (Apr–Sep). Dark = dry, lime = wetter.
RAMP = [(0, "#17271D"), (8, "#1E3A2C"), (16, "#2C5A3A"), (24, "#4F7A3A"), (31, "#9CC45A"), (35, "#CFE37A")]
RAMP_MAX = 35
TICKS = (0, 10, 20, 30)
NO_DATA = "#2A302B"

CSS = """
.pf-map { position: relative; width: 100%; background: transparent; border: 0; border-radius: 0; padding: 0;
  color: #5F6358; font-family: "Inter", sans-serif; overflow: visible; }
.pf-map svg { display: block; width: 100%; height: auto; max-height: 68vh; overflow: visible;
  filter: drop-shadow(0 12px 14px rgba(29,38,32,.12)); }
.pf-hint { position: relative; top: auto; left: auto; display: inline-flex; align-items: center; gap: 8px;
  margin: 4px 0 12px; font-size: 11px; font-weight: 700; letter-spacing: .13em;
  text-transform: uppercase; color: #55622F; }
.pf-hint::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: #8EAD4F; }
.pf-region { stroke: #F7F3EA; stroke-width: 2.1; stroke-linejoin: round; cursor: pointer; outline: none;
  transition: filter .2s ease, stroke-width .2s ease; }
.pf-region:hover, .pf-region.is-hot { filter: brightness(1.3) saturate(1.1); }
.pf-outline { fill: none; pointer-events: none; stroke-linejoin: round; }
.pf-region:hover, .pf-region.is-hot { stroke: #FFFFFF; stroke-width: 3.2; filter: brightness(1.22) saturate(1.12); }
.pf-outline.sel { stroke: #CFE37A; stroke-width: 5; }
.pf-outline.hot { stroke: #FFFFFF; stroke-width: 3.5; }
.pf-outline.focus { stroke: #FFFFFF; stroke-width: 4; stroke-dasharray: 7 4; }
.pf-label { fill: #FFFFFF; font-weight: 700; text-anchor: middle; dominant-baseline: central; cursor: pointer;
  paint-order: stroke; stroke: rgba(12, 25, 16, .95); stroke-width: 3.6px; stroke-linejoin: round; user-select: none; }
.pf-map.is-narrow .pf-label.small { display: none; }
.pf-tip { position: absolute; z-index: 2; pointer-events: none; max-width: 260px; padding: 8px 12px; border-radius: 8px;
  background: #FFFFFF; border: 1px solid #E2D9C4; color: #1D2620; font-size: 13px; line-height: 1.45;
  box-shadow: 0 8px 24px rgba(29,38,32,.14); }
.pf-tip b { display: block; font-family: "Plus Jakarta Sans", "Inter", sans-serif; font-size: 15px; }
.pf-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 20px; margin: 0 auto 8px;
  font-size: 12px; font-weight: 600; color: #5F6358; }
.pf-scale { width: 260px; }
.pf-scale { position: relative; width: 240px; max-width: 100%; padding-bottom: 16px; }
.pf-ramp { height: 8px; border-radius: 4px; }
.pf-tick { position: absolute; top: 12px; transform: translateX(-50%); font-variant-numeric: tabular-nums; }
.pf-tick:first-of-type { transform: none; }
@media (prefers-reduced-motion: reduce) { .pf-region { transition: none; } }
"""

JS = """
export default function ({ data, parentElement, setTriggerValue }) {
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, cls) => { const n = document.createElementNS(NS, tag); if (cls) n.setAttribute("class", cls); return n; };
  let host = parentElement.querySelector(".pf-map");
  if (!host) { host = document.createElement("div"); host.className = "pf-map"; parentElement.appendChild(host); }
  host.replaceChildren();

  const hint = document.createElement("div");
  hint.className = "pf-hint";
  hint.textContent = data.hint;
  const svg = el("svg");
  svg.setAttribute("viewBox", `0 0 ${data.w} ${data.h}`);
  svg.setAttribute("role", "group");
  svg.setAttribute("aria-label", data.title);
  const shapes = el("g"), outlines = el("g"), labels = el("g");
  labels.setAttribute("aria-hidden", "true");
  const sel = el("path", "pf-outline sel"), hot = el("path", "pf-outline hot");
  outlines.append(sel, hot);
  svg.append(shapes, outlines, labels);
  const tip = document.createElement("div");
  tip.className = "pf-tip";
  tip.hidden = true;
  host.append(hint, svg, tip);

  const pick = (r) => setTriggerValue("region", r.key);   // the English key goes back to Python
  let current = null;
  const place = (x, y) => {
    const box = host.getBoundingClientRect();
    let left = x - box.left + 16, top = y - box.top + 16;
    if (left + tip.offsetWidth > box.width - 8) left = x - box.left - tip.offsetWidth - 16;
    if (top + tip.offsetHeight > box.height - 8) top = y - box.top - tip.offsetHeight - 16;
    tip.style.left = `${Math.max(8, left)}px`;
    tip.style.top = `${Math.max(8, top)}px`;
  };
  const show = (r, x, y, focus) => {
    if (current && current !== r) current.node.classList.remove("is-hot");
    current = r;
    r.node.classList.add("is-hot");
    hot.setAttribute("d", r.d);
    hot.setAttribute("class", focus ? "pf-outline focus" : "pf-outline hot");
    const name = document.createElement("b");
    name.textContent = r.name;
    tip.replaceChildren(name, document.createTextNode(r.note));
    tip.hidden = false;
    place(x, y);
  };
  const hide = () => {
    if (current) current.node.classList.remove("is-hot");
    current = null;
    hot.removeAttribute("d");
    tip.hidden = true;
  };
  // Screen position of a point in map units (the drawing is scaled and centred inside the svg box).
  const toScreen = (x, y) => {
    const m = svg.getScreenCTM();
    return m ? [m.a * x + m.e, m.d * y + m.f] : [0, 0];
  };

  for (const r of data.regions) {
    const p = el("path", "pf-region");
    p.setAttribute("d", r.d);
    p.setAttribute("fill", r.fill);
    p.setAttribute("fill-rule", "evenodd");
    p.setAttribute("tabindex", "0");
    p.setAttribute("role", "button");
    p.setAttribute("aria-label", `${r.name}. ${r.note}`);
    r.node = p;
    const t = el("text", r.small ? "pf-label small" : "pf-label");
    t.setAttribute("x", r.lx);
    t.setAttribute("y", r.ly);
    t.textContent = r.name;
    for (const n of [p, t]) {
      n.addEventListener("click", () => pick(r));
      n.addEventListener("pointermove", (e) => show(r, e.clientX, e.clientY, false));
      n.addEventListener("pointerleave", hide);
    }
    p.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r); }
    });
    p.addEventListener("focus", () => { if (p.matches(":focus-visible")) show(r, ...toScreen(r.lx, r.ly), true); });
    p.addEventListener("blur", hide);
    shapes.appendChild(p);
    labels.appendChild(t);
    if (r.key === data.selected) sel.setAttribute("d", r.d);
  }

  const legend = document.createElement("div");
  legend.className = "pf-legend";
  const title = document.createElement("span");
  title.textContent = data.legend;
  const scale = document.createElement("div");
  scale.className = "pf-scale";
  const ramp = document.createElement("div");
  ramp.className = "pf-ramp";
  ramp.style.background = data.ramp;
  scale.appendChild(ramp);
  for (const [label, pos] of data.ticks) {
    const tick = document.createElement("span");
    tick.className = "pf-tick";
    tick.style.left = `${pos}%`;
    tick.textContent = label;
    scale.appendChild(tick);
  }
  legend.append(title, scale);
  host.appendChild(legend);

  // Labels keep a readable size on small screens; the smallest regions lose their label below 600 px.
  const fit = () => {
    const m = svg.getScreenCTM();
    const scale = m && m.a > 0 ? m.a : 1;   // screen pixels per map unit
    labels.setAttribute("font-size", Math.max(15, 12 / scale).toFixed(1));
    host.classList.toggle("is-narrow", data.w * scale < 600);
  };
  fit();
  const watch = new ResizeObserver(fit);
  watch.observe(host);
  return () => { watch.disconnect(); host.replaceChildren(); };
}
"""

_MAP = st.components.v2.component("pf_region_map", css=CSS, js=JS)


def _merc(lon, lat):
    return math.radians(lon), math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [ring for poly in polys for ring in poly]


@lru_cache(maxsize=1)
def shapes():
    """(width, height, {region: dict(d=SVG path, lx=label x, ly=label y)}) in a Mercator projection."""
    feats = json.loads(GEOJSON.read_text(encoding="utf-8"))["features"]
    pts = [_merc(*pt) for f in feats for ring in _rings(f["geometry"]) for pt in ring]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y1 = min(xs), max(ys)
    k = (WIDTH - 2 * PAD) / (max(xs) - x0)
    height = round((y1 - min(ys)) * k + 2 * PAD)

    def px(lon, lat):
        x, y = _merc(lon, lat)
        return (x - x0) * k + PAD, (y1 - y) * k + PAD

    out = {}
    for f in feats:
        d = "".join("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in (px(*pt) for pt in ring)) + "Z"
                    for ring in _rings(f["geometry"]))
        lx, ly = px(f["properties"]["label_lon"], f["properties"]["label_lat"])
        out[f["properties"]["name"]] = dict(d=d, lx=round(lx, 1), ly=round(ly, 1))
    return WIDTH, height, out


def _mix(a, b, f):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02X}" for x, y in zip(ca, cb))


def color(share):
    """Fill colour for a per cent value (None = no data)."""
    if share is None:
        return NO_DATA
    v = max(0.0, min(float(RAMP_MAX), float(share)))
    for (a, ca), (b, cb) in zip(RAMP, RAMP[1:]):
        if v <= b:
            return _mix(ca, cb, (v - a) / (b - a))
    return RAMP[-1][1]


def render(shares, notes, *, key, on_click, selected=None, title="", hint="", legend=""):
    """Draw the map.

    shares: {region: per cent of a typical crop's water need that rain covers, or None if unknown}.
    notes: {region: one line shown under the region name in the tooltip}.
    on_click: callback run when a region is clicked. Read the English key with clicked(key) inside it.
    """
    w, h, geo = shapes()
    # name = local label shown in the SVG; key = English region key used for clicks and selection.
    regions = [dict(key=name, name=region_name(name), d=s["d"], lx=s["lx"], ly=s["ly"], small=name in SMALL,
                    fill=color(shares.get(name)), note=notes.get(name, ""))
               for name, s in geo.items()]
    ramp = "linear-gradient(90deg, " + ", ".join(f"{c} {100 * v / RAMP_MAX:.1f}%" for v, c in RAMP) + ")"
    ticks = [(f"{v}%", round(100 * v / RAMP_MAX, 1)) for v in TICKS]
    data = dict(w=w, h=h, regions=regions, selected=selected, title=title, hint=hint, legend=legend,
                ramp=ramp, ticks=ticks)
    return _MAP(key=key, data=data, on_region_change=on_click)


def clicked(key):
    """Name of the region just clicked on the map with this key, or None."""
    state = st.session_state.get(key)
    try:
        return state["region"]
    except (KeyError, TypeError):
        return getattr(state, "region", None)
