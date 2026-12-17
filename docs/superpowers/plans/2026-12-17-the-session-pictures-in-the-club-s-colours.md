# Plan: round 87, the session pictures in the club's colours

Spec: `docs/superpowers/specs/2026-12-17-the-session-pictures-in-the-club-s-colours-design.md`
(Rulings 4201–4247; §3 binds over §2). Built on top of round 86. Each task test-first.

1. **The setting.** `Appearance.session_tint` (CoverTint, after `welcome_style`), migration
   `0034_session_tint` (next free number), the form's copy as for `cover_tint`, the «Home
   page» section, `FORM_ONLY` and the field-order pin. Tests: stored; kept when a style, a
   look code or a plan is applied; read-only for a viewer.
2. **The filters.** `Theme.picture_filters` from the palette (light and dark matrices, the
   builder's formulas). Tests: empty for As taken; the matrices for a few club colours; the
   duotone equals the cover's numbers.
3. **The sheet and the templates.** `pic-colours.css` (cap 900), its link before `tint.css`,
   the SVG on the existing lines of home.html and session_detail.html. First test: As
   taken pages unchanged byte for byte. Then: present only where 4225–4229 say;
   `:not(.is-cancelled)`.
4. **In Chromium.** Red and blue photos in Club colours within 0.03 OKLab of each other
   in light and dark; soft tint closer than as taken; forced colours and print as taken;
   the cancelled hero grey; the view transition from card to page keeps the tint;
   screenshots at deviceScaleFactor 2 (cards in light and dark, a session page).
5. **The editor.** `_CHOICES`, `preview_appearance`, the `text` dict, the one name in
   `appearance-admin.js` (cap 17600, Ruling 4241, the exact pins moved). Test: the home
   preview's URL carries the choice and redraws.
6. **Words.** README (the cover tint's paragraph, plus Ruling 4242's sentence), the
   test-tour step (4247), `tests/test_german_round87.py` xfail (4246).
7. **What the builder decided.** §4 with Rulings 4250a….
