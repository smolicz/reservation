# Round 15: on the home screen — plan

Spec: docs/superpowers/specs/2026-12-16-home-screen-design.md (Rulings
126–134; §8 is binding over earlier sections).

Global constraints:
- Starts after round 14 (share picture) is merged: `signups/share_picture.py`
  exists on the branch.
- Tests first: write the test, see it fail for the right reason, then the
  code. Run the full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German). Tests comparing English text use `translation.override("en")`
  or `HTTP_ACCEPT_LANGUAGE="en"`.
- No "http" text in templates or static files (a test scans them).
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief. Several commits are welcome (one per
  step below).

## Task 1 — home-screen icons and manifest (all rulings)

Files: new `theming/fonts.py`, new `theming/icons.py`, `theming/views.py`,
`theming/urls.py`, `theming/admin.py` (only `readonly_fields`,
`get_fieldsets` and the new display method), `signups/share_picture.py`
(imports only), `signups/templates/signups/base.html` (head only), new
`tests/test_home_screen.py`, `tests/test_fonts_module.py`.

1. **Font module (§8.3).** Move the round 14 font loader, subset ranges and
   run helpers into `theming/fonts.py` with public names: `FONT_DIR`,
   `stem_for(font_key)`, `load(stem, subset, size, weight)`,
   `subset_of(text)` and whatever run helper the share picture uses.
   `signups/share_picture.py` imports them; no behaviour change, its tests
   pass untouched. A short test file covers `stem_for` (every key, standard,
   unknown) and that `load` returns a font whose weight axis is set
   (compare the ink width of "W" at 400 and 700).
2. **Renderer (Rulings 126–128, 133; §8.4–8.7, 8.11).** `theming/icons.py`
   with `ICONS` and `render_icon(theme, logo_bytes, kind) -> bytes` (PNG).
   Geometry tests from §8.13 first.
3. **Views and routes (Rulings 126, 129, 130; §8.2, 8.8, 8.9, 8.11).**
   `_cache_headers` extracted and used by logo, cover, icons and manifest;
   `app_icon(request, name)` and `manifest(request)`; routes in
   `theming/urls.py`. Tests: status, content types, sizes/modes, caching
   with matching/old/no `v`, `drop_vary`, HEAD, POST 405, unknown icon 404.
4. **Head tags (Ruling 131).** Three tags in `base.html` after the
   `rel="icon"` link, with `theme.version`. Tests: home and session page
   have them; admin index and the confirmation email do not; the `v`
   changes after an appearance save.
5. **Admin preview (Ruling 132; §8.12).** `home_screen_icons` display
   method with captions and help. Tests on the change page and on a
   view-only user's page.

Report: commits, suite count, new msgids (exact English), any deviation
from the spec with the reason, and the paths of four sample PNGs you wrote
to the scratchpad (letter and logo club, apple and maskable) so the
controller can look at them.
