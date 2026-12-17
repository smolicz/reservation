# Round 73: finishing touches (polish)

Date: 2026-12-17. Status: decided (no questions; every choice is a ruling).

## 1. Why

Three small flaws, each seen on the merged stack, make finished pages look unfinished. None needs
a new setting; each is a rule or two in a stylesheet that already loads where the flaw shows, or
one condition for loading one.

## 2. Rulings

- **2068 — no «·» before a colour dot.** On the families' pages a session's categories are joined
  by «·» (site.css, `.category-label:not(:last-child)::after`). A category with a colour carries
  a dot before its name, and `.category-label:has(.dot)` is an inline-block (site.css), so when the
  next label wraps to a new line the «·» stays behind at the end of the line, as it did before a
  sign until Ruling 2067. The dot already separates: before a label with a dot there is no «·»,
  only the gap, exactly as 2067 did for signs. The rule joins 2067's in `signs.css`, which then
  loads wherever a shown category has a sign **or a colour** (`any_sign` becomes `any_mark`; its
  docstring says why; Ruling 2024 is amended, its tests re-stated: a page without signs and
  without colours still links no signs.css). site.css stays pinned.
  - The selector: `.categories .category-label:has(+* :is(.sign,.dot))` for both 2067 rules.
  - signs.css's cap rises from 1,400 to 1,500 bytes if needed.
  - The month overview's dots are not category labels and do not change.
- **2069 — tick-box labels use the row.** Django's admin gives every `.vCheckboxLabel` a 160 px
  width (the label column's), so «Nur das Logo in der Kopfzeile» takes two lines and «Eine kleine
  Feier, wenn eine Anmeldung bestätigt ist» three, beside an empty field column. In the editor's
  own style block: `.appearance-fields .checkbox-row .vCheckboxLabel{width:auto;flex:1 1 auto}`
  (or the equivalent that the rendered markup needs), so each label takes one line where the row
  has room and wraps inside the row where it has not. Only the Appearance editor; other admin
  pages are Django's as they are.
- **2070 — the picture beside the welcome fills the card, within reason.** From 48rem the
  picture beside the welcome is 4 / 3 at the top of the card and never stretched (Ruling 1442,
  against a 261 × 1015 px stretch at 1,000 characters). With round 71's headline a short welcome
  now makes the card taller than the picture: at 1,280 the card is 219 px and the picture 196,
  leaving a white strip under it. Amending 1442: the picture stretches to the card's full height
  but never past **4 / 5** (portrait) of its own width; past that, as before, it keeps its height
  at the top and a longer text runs on below its level. The crop follows the organiser's focus
  point as today (`object-fit: cover` with the focus position). The card becomes the size
  container (`container-type: inline-size` on `.welcome-beside`) so the cap is
  `calc((100cqi - 1.25rem) / 2 * 5 / 4 + 2.5rem)` with the bleed margins counted; the
  implementer checks the arithmetic in the browser. At least 4 / 3 still: a short text keeps the
  card as high as the picture. Below 48rem nothing changes (the picture is the card's header,
  16 / 9). cover.css's cap is 1,500 bytes.

## 2b. Builder check (Rulings 2071–2075, folded in; they win over §2 where they differ)

- **2071 — the dot rule and its loading.** Both of 2067's selectors become
  `.categories .category-label:has(+* :is(.sign,.dot))` (specificity (0,3,1) still beats
  site.css's (0,2,1); `+*` skips the space between labels; a sign's disc holds `.sign`; the «+N»
  label has neither, so the «·» before it stays). signs.css's cap is 1,500. `any_sign` becomes
  `any_mark` (`signups/categories.py`, `signups/views.py`, `theming/admin.py`), true when a shown
  category has a `sign_key` or a `colour_hex` (never the raw `colour`: an unknown stored key
  draws no dot). The context key `has_signs` and the two templates stay as they are. The filter
  row's chips count too (their signs need the sheet; their colours alone load it for nothing,
  accepted). Emails draw no category labels; nothing there.
- **2072 — the tick-box rule.** Django 5.2's `forms.css` gives `.aligned label` both
  `width:160px` and `min-width:160px`; the row is already flex. The rule, one line in the editor's
  first style block, top level (not inside the container block, whose lines are pinned):
  `.appearance-fields .vCheckboxLabel{width:auto;min-width:0;flex:1 1 0}`. The help stays under
  the row as now.
- **2073 — the picture's box.** The picture is P = (W + 1.25rem) / 2 wide, W being the card's
  content width (`100cqi` with `.welcome-beside` the inline-size container), so the floor is
  `calc((100cqi + 1.25rem) * .375)` (4 / 3) and the cap `calc((100cqi + 1.25rem) * .625)` (4 / 5);
  §2's formula overshot by about 15 px. `aspect-ratio:auto` (an explicit stretch ignores a ratio,
  and the 16 / 9 of the narrow rule would leak), `place-self:stretch`, and the image out of the
  flow (`position:absolute; inset:0` in a positioned cover) so a portrait photo's own height
  never drives the row. Measured in Chromium at W = 1,000: short text 366.8 px (0.750), medium
  497 px (1.017, the card filled), very long 611.25 px (1.250) at the top. cover.css's cap is
  1,600 bytes. The focus point is top / middle / bottom only, so a taller box crops a landscape
  photo at the sides, centred; accepted.
- **2074 — the tests that change.** In `tests/test_category_signs.py`: the budget, the 2067 rule's
  selector, and the loading tests whose fixtures have colours (`test_the_link_only_where_a_sign_
  shows`, the byte-for-byte page test, the editor preview tests, the «+N» test) are re-stated:
  colour-less fixtures for «neither», a colours-only case that links the sheet;
  `monkeypatch.setattr(module, "any_mark", …)`. In `tests/test_cover_style.py`, the beside test's
  `aspect-ratio: 4 / 3` and `place-self: start stretch` become the new rules, its "never
  stretched" comment is amended, and the cap is 1,600; new pins for the container and the two
  heights. Ruling 1442's spec gets a line saying 2070 amends it.
- **2075 — browsers.** Chromium is measured; Firefox and Safari follow the same standards
  (`cqi` in `min-height`/`max-height`, a spanning item's minimum in `1fr` rows); where a browser
  lacks container units the declarations drop and the picture is as before (4 / 3 at the top is
  gone with `aspect-ratio:auto`, so the floor needs a fallback: keep `aspect-ratio: 4 / 3` in a
  rule that `@supports not (height: 1cqi)` restores, or accept). Decided: accept; every browser
  Django 5.2 supports has container units.

## 3. Out of scope

New settings; site.css; any change to the band or large cover; the month overview's dots.

## 4. Testing

Each rule through the stylesheet's text (one rule per selector, pinned) and the loading condition
through rendered pages (a club with colours only now links signs.css; with neither, not). Browser
check at 320, 390, 1,280 and 1,440: no dangling «·» with colour dots (and with signs, as before);
tick-box labels on one line at 1,280; the beside picture's bottom meets the card's bottom for a
headline with two lines of text, and stops at 4 / 5 for a 1,000-character welcome; light, dark,
forced colours; axe clean.

## 5. Sources

- Ruling 2067 (round 64's review) for the separator; Ruling 1442 (round 58's review) for the
  stretch it amends.
