# Plan: the previews follow the form (round 75)

Spec: `docs/superpowers/specs/2026-12-17-previews-follow-the-form-design.md` (Rulings
3001–3008, 2651–2655, builder check 3021–3028). Every task: test first, see it fail for the
right reason, implement, run the neighbouring tests, commit with only your files staged by
path.

Rules for the implementer:
- site.css is pinned: never touch it.
- appearance-admin.js: cap 17000 → 17500; its exact size and SHA are pinned in
  test_card_style.py, test_editor_sections.py, test_header_edge.py, test_motion.py,
  test_own_styles.py (update all to the final file once, at the end of the last task that
  changes it), and `<= 17000` assertions in twelve tests (listed in the spec's builder
  check section of the round-75 builder report: test_card_style, test_cover_style,
  test_cover_tint, test_dark_mode_editor, test_earlier_looks, test_header_edge,
  test_logo_alone, test_month_overview, test_motion, test_text_size, test_theming,
  test_two_colour_styles) become 17500. look-code.js cap 3700 → 3800.
- The editor's style block: add rules after the existing ones; the block must keep
  starting with `{{ block.super }}` and the look-thumb link (test_look_thumb.py).
- Never run makemessages or compilemessages, never stage `locale/`. List new msgids.
- Sub-rulings: 3050a, 3050b, … in the spec's last section.

## Task 1 — headings follow the dark mode choice (3001, 3021)

theming/admin.py, change_form.html, tests/test_always_dark.py (helper and cases), new tests:
every variant present per preview, exactly one `.saved` (the stored choice; after a failed
save the typed one), the six `:has` rules and the default-hiding rule in the style block, a
viewer sees the saved words. Chromium: choose each option without saving; the visible
heading follows (read `innerText` of the `<p>`); screenshot. Commit.

## Task 2 — the chosen logo in all three previews (3002, 3022)

theming/admin.py (`preview_appearance`, `preview_view`, `email_preview_view`),
appearance-admin.js; tests for `logo=new` / `logo=none` on both views (stand-in type,
BLANK url, header and welcome card drawn; `none` hides a saved logo), and the script's
behaviour in the existing node harness if one covers the load handler (grep tests for how
appearance-admin.js is run). Chromium: choose a PNG without saving; all three previews show
it in the header (and the welcome card where it shows), also with «Logo only in the
header» ticked; choose another file: it replaces it; clear the file: the saved logo (or
none) is back. Commit (sizes and pins updated in Task 5).

## Task 3 — Your styles in line (3003–3008, 3023–3028)

change_form.html style block (3023, 3024), theming/forms.py (3025, 3026, 3028 placeholder),
look-code.js (3027) and its cap tests; tests/test_look_for_a_season.py,
tests/test_german_round51.py (mark the German assertions for the main session: keep them
expecting «Erster Tag»/«Letzter Tag»/«Stil wählen» and list them as needing German),
look-code node tests for 3027. Chromium at 1280 and 390: Paste a code beside its label,
box and Copy both 44px, the plan rows read «First day»/«Last day», «Choose a style»,
«Copied» gone after changing the club colour, the empty second colour box shows «Club
colour». Commit.

## Task 4 — the review of round 70 (2651–2654)

change_form.html: replace `.appearance-preview iframe{box-sizing:border-box}` with
`.appearance-preview iframe{inline-size:calc(100% - 2px)}` (update
`test_the_frames_fit_the_preview_column`); `.appearance-compare{margin-inline-start:4px}` in
the container block; the narrow colour-row rules outside the container block so a 499px
form (menu open, 150% zoom) clips no colour row. appearance-admin.js: `fit()` also from a
`ResizeObserver` on each fit-height frame. Chromium: at 1280/1440/1920 the email frame has
no inner scroll (`scrollHeight <= clientHeight` inside it); at 1024 fold and open the menu:
the email frame's height follows within a frame; the compare button's focus ring is whole
(screenshot); at 150% zoom with the menu open, the club colour and second colour rows are
whole. Commit.

## Task 5 — pins, the whole round

Update every pin of appearance-admin.js to the final size and SHA, and the caps. Full suite
`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`
(about 13–15 minutes). axe on the editor (light and dark admin) with a chosen logo and each
dark mode choice. Spec's last section (3050a…), commit, report: commits, msgids, the
suite's last line, the final size and SHA of appearance-admin.js and look-code.js,
screenshots.
