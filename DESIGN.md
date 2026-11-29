# DESIGN.md — Plant + Frost design rules

These rules apply to every UI change in this repo. Read them before designing anything.

## 0. Stack reality (read first)

This repo is **Python + Streamlit**. It has no `package.json`, no Tailwind config, no `globals.css`,
no React components and no shadcn/ui. Styling is one CSS string in `ui.py` (`CSS`) and per-page
CSS in `views/satellite.py` (`DARK_CSS`). All rules below are written for this stack.

If the target project is another repo (for example `Wordzone`), it must be audited first.
This audit has not been done for that repo yet.

## 1. Fonts (updated from the design guide)

| Role           | Font                 | Weight / style                                    |
|----------------|----------------------|---------------------------------------------------|
| Main headings  | Plus Jakarta Sans    | ExtraBold 800                                     |
| Sub-headings   | Plus Jakarta Sans    | Bold 700                                          |
| Body text      | Inter                | Regular 400                                       |
| Navigation     | Inter                | Bold 700, UPPERCASE, 1px letter spacing           |
| Buttons        | Inter                | SemiBold 600                                      |
| Small labels   | Inter                | Medium 500                                        |
| Numbers, IDs   | IBM Plex Mono        | Regular 400 (optional)                            |

Load fonts from Google Fonts only, in the `@import` at the top of `CSS` in `ui.py`.
Generic fonts (Arial, Roboto, Open Sans, system-ui, Segoe UI) are never a primary font.
Fraunces, Manrope and Source Sans are no longer used.

## 1a. Buttons and navigation (from the design guide)

- **Primary:** solid green `#1F5135`, white SemiBold text, rectangle with 4px corners, min width 200px,
  padding 12px 24px. Hover: `#173F29`. This is the main action (for example "Explore Your Region").
- **Secondary:** white background, text `#1E3A2C`, 1px border `#D5DFE8`, same size as primary.
  Hover: border `#1E3A2C`. For the second action (for example "Discover How It Works").
- **Navigation:** uppercase, Inter Bold, 1px letter spacing, text `#1E3A2C`. The current page is
  underlined in `#1F5135`. Hover changes the colour with a short transition.
- Avoid large corner radii, gradients, shadows and playful elements.

## 2. Colour

- **One dominant colour:** forest `#1E3A2C`.
- **One accent:** lime `#CFE37A`. Use it for the single most important action on a screen.
- Surface: warm off-white `#F7F3EA`. Text: ink `#1D2620`.
- Every colour is a CSS variable on `:root` (for example `--dominant`, `--accent`).
  Today the palette is a Python dict `C` in `ui.py`. It must be emitted as `:root` variables.
- Risk colours (safe, watch, danger, critical) carry meaning only. Never use them as decoration.
- **Banned:** purple or indigo gradients on white, and any decorative gradient.
  A gradient is allowed only as a dark scrim over a photo (see section 7).

## 3. Spacing

- 8px rhythm. Every margin, padding and gap is a multiple of 8px.
  4px is allowed for hairlines and icon offsets only.
- Use `gap` in grids and flex rows, not per-element margins.
- Current code mixes 6, 10, 14, 18, 22 px and rem values. Fix this when touching a component.

## 4. Type scale

- Weight extremes only: **200** for large light figures and intro text, **800** for headings and
  key numbers. Do not use 400, 500 or 600 for headings.
- Size steps of **3x**, not 1.5x (for example 12 → 36 → 108 px).
- Open question (section 9): 200 for body text hurts readability on phones.

## 5. Components

**shadcn/ui: not in this repo.** Do not add it without an approved decision.

Reuse these real components. Do not hand-roll them.

| Need                      | Import / call                                         | Source                     |
|---------------------------|-------------------------------------------------------|----------------------------|
| Page CSS                  | `ui.inject_css()`                                     | `ui.py`                    |
| Section heading           | `ui.section_head(eyebrow, title, lead)`               | `ui.py`                    |
| Stat tile                 | `ui.tile(label, value, sub)`                          | `ui.py`                    |
| Circular score            | `ui.circle(score, size, stroke)`                      | `ui.py`                    |
| Status banner             | `ui.banner(level, low, day, crop_name, ft)`           | `ui.py`                    |
| Risk chip / bar           | `ui.risk_chip(level)`, `ui.level_bar(level)`          | `ui.py`                    |
| 7-night strip             | `ui.night_strip(fc, ft)`                              | `ui.py`                    |
| Legend / bar / stars      | `ui.legend()`, `ui.bar(label, value)`, `ui.stars(n)`  | `ui.py`                    |
| Charts                    | `ui.forecast_chart`, `ui.history_chart`, `ui.ranking_chart`, `ui.factors_chart` | `ui.py` |
| Footer                    | `ui.footer()`                                         | `ui.py`                    |
| Region / crop pickers     | `ui.pick_region(key, label)`, `ui.pick_crop(key, label)` | `ui.py`                 |
| Clickable region map      | `regionmap.render(shares, notes, key=..., on_click=...)` | `regionmap.py`          |
| 3D-style crop picture     | `crop_icon(key, size, label)`                         | `crop_art.py`              |
| Photo background          | `ui.bg_style("hero")`                                 | `ui.py`                    |
| Threat card pattern       | `_threat_card(th)`                                    | `views/alerts.py`          |
| Crop card pattern         | `_card(i, r, season, water)`                          | `views/advisor.py`         |
| Dark dashboard panels     | `_tile`, `_bar`, `_ring`                              | `views/satellite.py`       |

Import style: `import ui`, then `ui.circle(...)`. Do not copy a component into a view.

All visible text goes through `from i18n import t`. Do not hardcode strings in views.

## 6. Forbidden

- **Three rounded cards in a row.** Use two columns, a list, or a table.
- **Centred-everything heroes.** Hero text is left-aligned.
- **Drop shadows on everything.** Cards have no shadow by default. One elevation token may be
  used on floating elements only (map controls, dialogs), and it must stay under 0.08 opacity.

## 7. Photo background (landing page)

- A single full-bleed photo behind the hero. One dark scrim over it (the only allowed gradient).
- The file is `assets/hero.jpg`, about 1600 px wide, under 400 KB. `ui.bg_style("hero")` reads it.
- Without the file, the hero shows a flat forest colour with faint contour lines.
- Photos are supplied by the team. Photo hosts are not reachable from the build environment.

## 7a. Satellite dashboard (dark design system)

Decided by the owner: the dashboard keeps its own dark palette (answers question 4 in section 9).
Code: `DARK_CSS` in `views/satellite.py`. Tokens are CSS variables on `body:has(.st-key-sat_root)`.

| Token            | Value                         | Use                                          |
|------------------|-------------------------------|----------------------------------------------|
| `--sx-bg`        | `#080F1D`                     | Page background (flat, no gradient)          |
| `--sx-surface`   | `#0B1424`                     | Inputs and the map frame                     |
| `--sx-text`      | `#F1F5FA`                     | Primary text, values                         |
| `--sx-muted`     | `#9BAFC5`                     | Secondary text, labels                       |
| `--sx-faint`     | `#71859D`                     | Hints, small print, section eyebrows         |
| `--sx-accent`    | `#A5D64A`                     | Current section, switches on, focus, primary button |
| `--sx-line`      | `rgba(155,175,197,.14)`       | Hairlines between sections and columns       |
| `--sx-line-strong` | `rgba(155,175,197,.28)`     | Input and button borders                     |

- **Layout.** The dashboard fills the whole page: no framed box around it. The top navigation and the language
  switch sit on the same dark background.
- **No box unless it has a job.** Content sits on the page background. Sections are split by 1px hairlines and
  whitespace. Frames are used only for the map (with its layer rail), inputs and buttons.
- **Statistics** (`_stats()`): columns split by vertical hairlines, small muted label, large Plus Jakarta Sans value.
  No card backgrounds. Two by two on phones.
- **Notes** (`_note()`): a 2px rule on the left (amber for warnings) and a Lucide icon, no filled box.
- **Icons:** Lucide outline icons only, from `icons.py` (`icons.svg()` inline, `icons.mask()` for CSS).
- **Corners:** 4px for inputs and buttons, 6px for the map frame. Pills only for switches.
- **Type:** Plus Jakarta Sans 800 for page titles and key numbers, 700 for section headings; Inter for everything else.
- **Tables** stay `st.dataframe` (sorting, search, download). `DARK_CSS` inverts their light canvas to dark navy.
- **Responsive:** at 1100px and below the section list becomes a scrollable row and the map comes before the field
  facts; at 900px the layer rail moves under the map; at 768px statistics go two by two.

## 7b. Dropdowns (all pages)

Every `st.selectbox` uses one design, set in `ui.py`: one surface with a 1px border, 40px high, 4px corners,
the Lucide `chevron-down` inside the field (no separate arrow block), a darker border on hover and a green border
with a soft ring on focus. Colours are the `--sel-*` variables: light values on `:root`, dark values on the dashboard.

## 8. Current violations (to fix after approval, not now)

| Rule                  | Where                                                              |
|-----------------------|--------------------------------------------------------------------|
| Banned font (Inter)   | `ui.py` body and footer; Plotly fonts; `views/satellite.py` chart  |
| 8px rhythm            | 6, 10, 14, 18, 22 px and rem values across `ui.py` and views       |
| Three cards in a row  | Home stat row (`views/home.py`), advisor top 3 (`views/advisor.py`), 4 step cards (home and method) |
| Shadows on all cards  | `[class*="st-key-card"]` in `ui.py`                                |

## 9. Open questions for the owner

1. Body font: Source Sans 3 instead of Inter. Confirm?
2. Body text at weight 200 is hard to read on phones. Allow 300 for body text?
3. 3x size steps give 12 → 36 → 108 px. Use this only for the hero, with a smaller body scale?
4. Satellite dashboard palette: decided. It keeps its own dark palette (section 7a).

5. Dominant colour: decided. The dominant colour is green. Buttons, active navigation and the
   main accent use `#1F5135` (hover `#173F29`). Text on light surfaces uses `#1E3A2C`.
   The photo overlay and the dark hero use `#0C1910`. Lime `#A9D94B` is not used on buttons any more.

## 10. Process

1. Audit the existing code before designing.
2. Write or change the design rules here first.
3. Do not generate UI until the owner approves the rules.
