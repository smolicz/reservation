# Round 23: a pattern for the header — plan

Spec: docs/superpowers/specs/2026-12-16-header-pattern-design.md (Rulings
206–212; §8 is binding over earlier sections).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"`.
- No "http" text in templates or static files (a test scans them); SVG
  tiles may carry the `xmlns="http://www.w3.org/2000/svg"` namespace only if
  that scanning test already allows it for SVG — check it first, and if it
  does not, ask nothing: write the tiles without the http text if the
  browsers accept it as a mask (test in Chrome), else extend the scan's
  allowance for the SVG namespace only, with a test.
- Rounds 20 and 22 run in parallel in signups/views.py, urls.py, admin.py,
  _meta.html and the email templates: do not edit those (§8.11).
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — the colour, the field and the band (§8.1–§8.7)

Files: `theming/palette.py`, `theming/models.py`, new
`theming/migrations/0007_pattern.py` (hand-written, AddField only),
`theming/history.py`, `theming/theme.py`,
`signups/templates/signups/base.html` (one line),
`signups/static/signups/site.css` (one block), new
`theming/static/theming/patterns/{dots,waves,confetti}.svg`, new tests
`tests/test_pattern_*.py`, extended `tests/test_first_steps.py`.

Design the three tiles with care: quiet, evenly spread, no visible seams
when repeated, 24–48 px. Dots: a few round dots of two sizes in an offset
grid. Waves: two gentle horizontal wave lines. Confetti: small rounded
bars and dots at a few angles. One colour (black; the mask uses alpha).

## Task 2 — the Appearance page (§8.8)

Files: `theming/forms.py`, `theming/admin.py` (`_CHOICES`,
`_DIFFERENCES`), `theming/static/theming/appearance-admin.js`,
`theming/templates/admin/theming/appearance/change_form.html` (one
attribute), extended `tests/test_earlier_looks.py` and
`tests/test_appearance_admin.py` (or wherever those tests live).

Then look at it in Chrome (Playwright; `require('playwright')` works,
`chromium.launch()` needs no options): home page with each pattern, both
header styles, light and dark, at 360 px with a long club name and at
1440 px; the Appearance page's live preview switching patterns. Run axe
(`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`)
on the home page with a pattern. Fix what looks wrong.

## Report

Commits, tests, the measured visibility table for the presets, screenshot
paths, axe results, every new msgid with context, the migration name, the
full-suite result.
