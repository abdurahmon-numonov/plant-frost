"""3D-style crop pictures (inline SVG) for the crop lists.

Each picture is drawn in a 100 x 100 box with soft light from the top left, a highlight and a shadow on the
ground, so it reads as a small 3D object. No image files and no internet needed.
crop_icon(key, size) returns the SVG text for one crop from core.CROPS.
"""
from html import escape

SHADOW = '<ellipse cx="50" cy="91" rx="30" ry="5" fill="url(#ca-shadow)"/>'


def _radial(gid, stops, cx="35%", cy="30%", r="75%"):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def _linear(gid, stops, x2="0", y2="1"):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient>'


COMMON = (_radial("ca-shadow", [(0, "rgba(29,38,32,.35)"), (1, "rgba(29,38,32,0)")], "50%", "50%", "50%")
          + _radial("ca-leaf", [(0, "#9BD46A"), (0.55, "#4E9A3A"), (1, "#24602A")], "30%", "25%", "90%")
          + _radial("ca-shine", [(0, "rgba(255,255,255,.85)"), (1, "rgba(255,255,255,0)")], "50%", "50%", "50%"))


def _shine(cx, cy, rx, ry, rot=-30):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#ca-shine)" transform="rotate({rot} {cx} {cy})"/>'


def _tomato():
    defs = _radial("ca-tom", [(0, "#FF9A7E"), (0.45, "#E8412F"), (1, "#9C1D14")])
    body = ('<path d="M50 32c-8-6-30-3-33 18-3 20 13 36 33 36s36-16 33-36c-3-21-25-24-33-18z" fill="url(#ca-tom)"/>'
            '<path d="M38 36c-6 8-8 24-2 40M62 36c6 8 8 24 2 40" stroke="#B42A1E" stroke-opacity=".35" '
            'stroke-width="2" fill="none" stroke-linecap="round"/>'
            + _shine(36, 47, 9, 5)
            + '<path d="M50 34l-9-8 7 2-2-9 5 7 5-7-2 9 7-2-9 8z" fill="url(#ca-leaf)" stroke="#1F5135" '
              'stroke-width=".8" stroke-linejoin="round"/>'
              '<path d="M50 27c0-5 1-9 4-12" stroke="#2E6B2F" stroke-width="3" fill="none" stroke-linecap="round"/>')
    return defs, body


def _pomegranate():
    defs = (_radial("ca-pom", [(0, "#F7798A"), (0.45, "#C81E37"), (1, "#6E0A1A")])
            + _linear("ca-pomc", [(0, "#D93A4F"), (1, "#7E1020")]))
    body = ('<path d="M42 28l-3-9 6 4 5-8 5 8 6-4-3 9z" fill="url(#ca-pomc)" stroke="#6E0A1A" stroke-width=".8" '
            'stroke-linejoin="round"/>'
            '<circle cx="50" cy="58" r="31" fill="url(#ca-pom)"/>'
            '<path d="M40 29h20" stroke="#6E0A1A" stroke-width="3" stroke-linecap="round"/>'
            + _shine(37, 46, 10, 6)
            + '<circle cx="64" cy="72" r="2" fill="#FFD6DC" fill-opacity=".35"/>')
    return defs, body


def _apricot():
    defs = (_radial("ca-apr", [(0, "#FFE29A"), (0.5, "#F6A23A"), (1, "#B8620F")])
            + _radial("ca-blush", [(0, "rgba(226,80,40,.65)"), (1, "rgba(226,80,40,0)")], "50%", "50%", "50%"))
    body = ('<circle cx="50" cy="59" r="30" fill="url(#ca-apr)"/>'
            '<clipPath id="ca-aprc"><circle cx="50" cy="59" r="30"/></clipPath>'
            '<circle cx="64" cy="66" r="22" fill="url(#ca-blush)" clip-path="url(#ca-aprc)"/>'
            '<path d="M50 30c-6 10-7 34 2 58" stroke="#B8620F" stroke-opacity=".45" stroke-width="2" fill="none"/>'
            + _shine(38, 47, 9, 5)
            + '<path d="M51 31c1-6 3-10 7-13" stroke="#5B3A1A" stroke-width="3" fill="none" stroke-linecap="round"/>'
              '<path d="M56 22c8-9 20-7 24-2-7 7-17 8-24 2z" fill="url(#ca-leaf)"/>'
              '<path d="M57 22c7-1 13-2 21-2" stroke="#1F5135" stroke-opacity=".5" stroke-width="1" fill="none"/>')
    return defs, body


def _melon():
    defs = _radial("ca-mel", [(0, "#FFF2B0"), (0.5, "#EBC14E"), (1, "#A27A1E")])
    net = "".join(f'<path d="M{18 + i * 11} {44 + abs(2 - i) * 4}c6 10 8 22 6 34" stroke="#FFF7D6" '
                  f'stroke-opacity=".45" stroke-width="1.4" fill="none"/>' for i in range(6))
    body = ('<g transform="rotate(-14 50 60)">'
            '<ellipse cx="50" cy="60" rx="40" ry="25" fill="url(#ca-mel)"/>'
            f'<clipPath id="ca-melc"><ellipse cx="50" cy="60" rx="40" ry="25"/></clipPath><g clip-path="url(#ca-melc)">{net}'
            '<path d="M10 58c20-6 60-6 80 0" stroke="#FFF7D6" stroke-opacity=".4" stroke-width="1.4" fill="none"/></g>'
            + _shine(36, 48, 12, 5, 0)
            + '<path d="M90 58c4-2 6-4 7-7" stroke="#6B4E14" stroke-width="3" stroke-linecap="round" fill="none"/></g>')
    return defs, body


def _grapes():
    defs = _radial("ca-grp", [(0, "#C9A6F0"), (0.45, "#7445B0"), (1, "#36185E")], "35%", "30%", "70%")
    berries = [(36, 40), (50, 38), (64, 40), (30, 53), (43, 52), (57, 52), (70, 53), (37, 65), (50, 64), (63, 65),
               (43, 76), (57, 76), (50, 86)]
    grapes = "".join(f'<circle cx="{x}" cy="{y}" r="8.5" fill="url(#ca-grp)" stroke="#2A1149" stroke-opacity=".35"/>'
                     f'<ellipse cx="{x - 3}" cy="{y - 3.5}" rx="2.6" ry="1.6" fill="#fff" fill-opacity=".6" '
                     f'transform="rotate(-30 {x - 3} {y - 3.5})"/>' for x, y in berries)
    body = ('<path d="M50 32c0-8 2-14 6-18" stroke="#5B3A1A" stroke-width="3" fill="none" stroke-linecap="round"/>'
            '<path d="M54 22c4-10 20-12 28-6-4 10-18 13-28 6z" fill="url(#ca-leaf)"/>'
            '<path d="M56 21c8-2 15-3 24-4" stroke="#1F5135" stroke-opacity=".5" stroke-width="1" fill="none"/>'
            + grapes)
    return defs, body


def _onion():
    defs = (_radial("ca-oni", [(0, "#FBE3BC"), (0.5, "#DE9C5E"), (1, "#8E4E22")])
            + _linear("ca-onit", [(0, "#C98A4A"), (1, "#E7B27A")]))
    body = ('<path d="M47 30c-2-8-1-14 3-18 4 4 5 10 3 18z" fill="url(#ca-onit)"/>'
            '<path d="M50 28c-14 10-32 20-30 38 2 15 14 22 30 22s28-7 30-22c2-18-16-28-30-38z" fill="url(#ca-oni)"/>'
            '<path d="M50 29c-8 14-12 34-6 58M50 29c8 14 12 34 6 58M50 29c-16 14-24 34-18 54M50 29c16 14 24 34 18 54" '
            'stroke="#8E4E22" stroke-opacity=".3" stroke-width="1.2" fill="none"/>'
            + _shine(37, 56, 8, 5)
            + '<path d="M44 88l-3 6M48 89l-1 6M52 89l1 6M56 88l3 6" stroke="#B98A5C" stroke-width="1.5" '
              'stroke-linecap="round"/>')
    return defs, body


def _wheat():
    defs = _radial("ca-wht", [(0, "#FFF0B5"), (0.5, "#E5B34A"), (1, "#9C6E1C")], "35%", "30%", "80%")

    def ear(angle):
        grains = "".join(
            f'<ellipse cx="{50 + side * 4.5}" cy="{24 + j * 8}" rx="4" ry="6.5" fill="url(#ca-wht)" '
            f'stroke="#8A5E14" stroke-opacity=".35" transform="rotate({side * 24} {50 + side * 4.5} {24 + j * 8})"/>'
            for j in range(5) for side in (-1, 1))
        awns = "".join(f'<path d="M{50 + side * 5} {22 + j * 8}l{side * 9} -12" stroke="#D9A640" stroke-width=".8"/>'
                       for j in range(4) for side in (-1, 1))
        return (f'<g transform="rotate({angle} 50 88)"><path d="M50 88V30" stroke="#C99A3A" stroke-width="2.4"/>'
                f'{awns}{grains}<ellipse cx="50" cy="18" rx="3.5" ry="6" fill="url(#ca-wht)"/></g>')

    body = ear(-22) + ear(22) + ear(0) + '<path d="M44 80h12" stroke="#7A9A3A" stroke-width="5" stroke-linecap="round"/>'
    return defs, body


ART = {"tomato": _tomato, "pomegranate": _pomegranate, "apricot": _apricot, "melon": _melon, "grapes": _grapes,
       "onion": _onion, "wheat": _wheat}


def crop_icon(key, size=72, label=""):
    """SVG picture of one crop. Unknown crops get an empty string."""
    draw = ART.get(key)
    if draw is None:
        return ""
    defs, body = draw()
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" role="img" aria-label="{escape(label)}" '
            f'style="display:block;flex:none"><defs>{COMMON}{defs}</defs>{SHADOW}{body}</svg>')
