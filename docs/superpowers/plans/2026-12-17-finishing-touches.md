# Plan: finishing touches (round 73)

Spec: `docs/superpowers/specs/2026-12-17-finishing-touches-design.md` (Rulings 2068–2070, the
builder's 2071–2075 win where they differ). Test first in every task; each new or changed test is
seen failing before its change. site.css stays byte for byte.

## Task 1 — no «·» before a colour dot (2068, 2071, 2074)

1. `tests/test_category_signs.py`: re-state the 2067 test for `:is(.sign,.dot)`; the budget to
   1,500; a colours-only club links signs.css on the home page, the category page, the session
   page and the editor's home preview; «neither» (no sign, no colour) links none; switch the
   loading tests' fixtures that meant «no sign» to colour-less ones where they meant «neither»,
   and re-state the byte-for-byte page test for «neither»; `any_mark` in the monkeypatch.
2. `signups/categories.py`: `any_sign` → `any_mark` (sign_key or colour_hex), docstring naming
   Rulings 2024 and 2068; callers in `signups/views.py` and `theming/admin.py`.
3. `signups/static/signups/signs.css`: both 2067 selectors with `:is(.sign,.dot)`; the comment
   says «No dot before a sign or a colour (Rulings 2067, 2068)».
4. Browser: 390 and 320, a session with three coloured categories that wrap: no «·» at a line's
   end; with signs as before; with «+N» the «·» before it stays.

## Task 2 — tick-box labels use the row (2069, 2072)

1. Test: the editor's first style block has the one line
   `.appearance-fields .vCheckboxLabel{width:auto;min-width:0;flex:1 1 0}` at top level (not in
   the container block); the container block's pinned lines are unchanged.
2. `theming/templates/admin/theming/appearance/change_form.html`: the line.
3. Browser at 1,280 and 1,440 (menu open): «Nur das Logo in der Kopfzeile», «Eine kleine Feier,
   wenn eine Anmeldung bestätigt wird», «Monatsübersicht zeigen» and «Titelbild entfernen» on one
   line each; at 390 as Django's responsive CSS has them.

## Task 3 — the picture beside fills the card, within 4 / 3 to 4 / 5 (2070, 2073, 2074)

1. `tests/test_cover_style.py`: the beside test's rules re-stated (`aspect-ratio:auto`,
   `place-self:stretch`, the container, min and max heights, the image absolute), its comment
   amended (Ruling 2070 amends 1442), the cap 1,600.
2. `signups/static/signups/cover.css`: in the 48rem block, the container on `.welcome-beside`,
   the cover's new rule, the image's rule; the comment says «Filled to the card's height, from
   4 / 3 to at most 4 / 5 (Ruling 2070 amends 1442)».
3. `docs/superpowers/specs/2026-12-16-a-cover-that-fits-design.md`: one line under 1442 saying
   Ruling 2070 amends it.
4. Browser at 1,280 and 800 (list and cards layouts, light and dark, soft and duo tints): plain
   welcome (picture as high as before), a headline with two lines (the picture's bottom meets the
   card's), 1,000 characters (picture 4 / 5 at the top, text runs on); the focus top / middle /
   bottom still shifts the crop; below 48rem unchanged; no sideways scroll; axe clean.

## Task 4 — what was built

Spec §6 «What was built» with sub-rulings 2080a… for anything decided on the way; README and the
test tour only if a sentence there is now wrong (the README's cover paragraph may say the
picture never stretches). Full suite once.
