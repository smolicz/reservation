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

## 6. What was built (Rulings 2080a–2080k)

Three commits, one per task, test first; site.css is byte for byte (20,190 bytes, its SHA as
pinned). signs.css is 1,438 bytes of 1,500, cover.css 1,498 of 1,600. No new words.

- **2080a — the round-64 spec gets two lines.** As 1442's spec gets one, Ruling 2024 there
  says that 2068 amends it (`any_mark`; pages with neither a sign nor a colour get no new
  bytes) and 2067 that 2068 does the same before a dot.
- **2080b — the «·» before «+N» stays, even where «+N» wraps.** Ruling 2071 keeps it, as the
  «+N» label has no mark. At 320 px a «More sessions» card on the session page ends a line
  with «Draussen im Wald ·» and starts the next with «+1», as between two labels without a
  mark. Accepted.
- **2080c — two more tests re-stated (beyond 2074's list).** Both are byte-for-byte tests
  whose fixtures have colours, so their coloured pages now link signs.css.
  `test_category_colours.py::test_no_colour_gives_the_markup_as_before` takes the link out
  along with the dots (on the session page with its line break), and checks that the plain
  pages have none. `test_dates_on_one_card.py::test_the_pages_without_kinds_are_served_as_before_round_63`
  takes the one link out with `without_round_73` before hashing, as `without_round_66` does
  for round 66, so the round-63 hashes stand unchanged.
- **2080d — how 2074's tests were re-stated.** `test_the_link_only_where_a_sign_shows` is now
  `…_where_a_sign_or_a_dot_shows`: a colour-less club for «neither», then the same club with
  a colour this version does not know («mauve»: no dot, no link), then one dot in the row is
  enough, as one sign was. The byte-for-byte page test now has two halves. Signs removed and
  colours kept, the badges become dots and the link stays. With neither (or only unknown
  values), the marks and the link go. New: `test_a_colour_alone_brings_the_link` (the home
  page, a category's page whose chosen category has no colour, a session page, the editor's
  home preview) and `test_any_mark_is_a_sign_or_a_colour_of_the_table`. The «+N» case
  (`four_and_plain`) loses Bbb's red, because a drawn dot would bring the link and make the
  «+N» and one-count tests prove nothing. `test_a_sign_or_a_colour_behind_the_plus_brings_no_link`
  and the editor's counterpart now run once for a sign and once for a colour behind «+1».
  `test_signs_cost_no_query` only renames the stub to `any_mark`. The two caps only loosen,
  so they cannot fail first: the old 1,400 is below the new 1,438 bytes. The «+N» tests also
  pass before (they guard against counting labels that are not drawn).
- **2080e — the tick-box line's place.** It goes right after
  `.aligned [role=group] label{width:auto;min-width:0}`, the radio groups' label rule: top
  level and before the container's two lines. The container block's text is now pinned by
  its SHA-256. Below 768 px Django's responsive.css comes later and its `flex: 1 0` wins.
  The labels are then as before: 347 px wide at 390, and only «Eine kleine Feier, wenn eine
  Anmeldung bestätigt wird» takes two lines.
- **2080f — `sizes` for beside stays (Ruling 1443).** It gives the width a 16:9 photo is drawn
  at in the 4 / 3 box, which is still the least the box is. A taller box crops the photo by
  its height and draws it up to 5 / 3 as wide. With the two files (640 and 1,600 px), the
  worst case is the 640 px file where the larger would be sharper. One such case: one pixel
  per point, picture cards at 800 px, a very long text, a 465 px high box, a photo drawn
  827 px wide. Accepted, as 1443 accepted the portrait photo. Changing `sizes` would send
  the large file for every short welcome.
- **2080g — the stretch, as built.** In the 48rem block: `container-type: inline-size` on
  `.welcome-beside`; on its `.cover`: `place-self: stretch; aspect-ratio: auto;` the
  `min-height` and `max-height` of 2073, and `position: relative`. Then
  `.welcome-beside .cover img { position: absolute; inset: 0; }`. tint.css's overlay still
  paints over the photo (it comes later in the tree), and its duotone blend still works
  inside the isolated cover.
- **2080h — measured in Chromium, 1,280 px.** The list layout has W = 500 and P = 260;
  picture cards have W = 980 and P = 500. Plain welcome: card 199, picture 260 × 195 (0.75),
  as before. Headline with two lines: before, the card was 215 and the picture 195, leaving
  a 16 px strip. Now the picture is 260 × 211 (0.81) and meets the card's lower edge (0 px).
  1,003-character welcome: the picture is 260 × 325 (1.25) at the top and the text runs on.
  With picture cards it is 500 × 573 (1.15), filling a 577 px card; at 800 px it is
  372 × 465 (1.25). Card heights are unchanged in every case. Below 48rem (390, 320) every
  number is as before. 1,440 matches 1,280, as both layouts have reached their widest.
- **2080i — the focus and a portrait photo.** I put a 900 × 1,600 striped photo in the
  picture and measured the box's colours (red at the top, green in the middle, blue at the
  bottom). Focus top shows red, middle green and bottom blue, both at 1,280 and at 390. With
  it, the cards stay 199 / 215 px as with a landscape photo, so the photo's own height
  never drives the row.
- **2080j — no dangling «·», measured.** With three coloured categories that wrap, at 320,
  390, 1,280 and 1,440: before, at 390, five «·» ended a line on the home page and five on
  the session page. After, none at any width, and signs.css is linked. Where two labels with a dot share a
  line, the gap is 13.9 px, as with signs. Signs alone, and signs mixed with dots, are as
  before (no «·» at a line's end). Neither signs nor colours: no signs.css, and the «·»
  between plain labels as before. The check database's stored raw colours («#f4b6c2») are
  not known to this version: no dot, no link. The editor's home preview links the sheet with
  colours and not without them.
- **2080k — light, dark, forced colours, axe.** On the home page, the session page and the
  Appearance editor, at 390 and 1,280, and for the picture beside in both layouts, with no
  tint, soft and duo, at 320, 390 and 1,280: axe found nothing and nothing scrolls sideways.
  The one exception is the editor in forced colours at 1,280. There axe reports the
  sidebar's current link (`a[aria-current="page"]`) for contrast. Django's category list
  reports the same in the same mode, so it predates this round.


## 7. Code review (Rulings 2081a–2081b)

- **2081a.** The tick-box label is as wide as its words (`flex:0 1 auto` in place of
  `flex:1 1 0`): it stays on one line where there is room and wraps inside the row where
  there is not, and the empty space to its right no longer ticks the box.
- **2081b.** The tour's long-welcome step says the text runs on beside the picture, past its
  lower edge.
