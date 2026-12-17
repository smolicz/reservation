# Plan: a logo for every background, one edge on a laptop (round 77)

Spec: `docs/superpowers/specs/2026-12-17-logo-for-every-background-design.md` (Rulings
3201–3203, builder check 3221–3228). Test first in every task; commit with only your files
staged by path.

Rules: site.css is pinned (never touched); cards.css cap 3500 (pinned rules at
test_picture_cards.py:437 and :548 stay as they are; add after them); never run
makemessages/compilemessages, never stage locale/; list new msgids (the dark mode help
text). The migration is `theming/migrations/0030_logo_dark_plate.py` (renumber if the
main session tells you another round took 0030). Sub-rulings: 3250a, 3250b, …

## Task 1 — knowing a dark logo (3221)

`theming/logo.py` gains `logo_needs_plate_on_dark(data: bytes) -> bool`; `_open_logo` moves
to or is re-exported from a place both icons.py and logo.py can import without a cycle.
Tests with generated PNGs (Pillow): dark blue words on transparent → True; the demo logo
(find it: grep the demo/sample code or static files for the FV Sonnenberg logo) → True;
white on transparent → False; an opaque PNG (any colours) → False; a JPEG → False; bytes
that are not an image → False; a mostly transparent logo with a little dark ink → decide by
the threshold and pin it. Calibrate the threshold and record it as 3250a.

## Task 2 — stored and on the Theme (3222, 3223)

Model field, migration with RunPython for an existing logo (test the migration function
directly), set on save and reset on remove (theming/forms.py where the logo is saved),
`Theme.logo_plate`. Tests: saving a dark logo stores True; a light one False; removing the
logo resets it; `Appearance.load()` (cached) carries it; LOOK unchanged; earlier looks and
styles unaffected.

## Task 3 — the plate in dark CSS only (3224) and the help text (3225)

theming/theme.py: the rule inside the dark media part of `Theme.css` and in
`css_for_mode("dark", …)` only when `logo_plate`; byte-for-byte equality tests for themes
without it (light, dark, always dark, every background); the programme and poster CSS
(light) never get it. models.py help text (new msgid) and the test that pins it
(test_always_dark.py:23-30, keep the German assertion expecting the main session's German
and list it). Chromium: the demo logo on the dark welcome card and in the light header in
dark mode, «Always dark» and device dark; the coloured header unchanged; a white logo with
no plate. Screenshots.

## Task 4 — one edge on a laptop (3226–3228)

cards.css: `.welcome,.subscribe{max-width:none}` after the 55rem block and
`.welcome>p,.welcome-words{max-width:65ch}`; tests that the pinned rules are unchanged and
the new ones follow them; cap. Chromium at 1280 and 1440 in the cards layout: the welcome
card, spotlight, month box and grid end at the same right edge (measure
getBoundingClientRect().right); the welcome text lines ≤ 65ch; at 390 nothing changes;
the beside layout unchanged. Screenshots.

## Task 5 — the whole round

README: one line on the plate (and that an unsaved logo shows without it). Full suite
(`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
axe on the home page in dark with the demo logo. Spec's last section (3250a…), commit,
report.
