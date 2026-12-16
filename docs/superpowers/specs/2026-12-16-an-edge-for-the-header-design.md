# Round 61: an edge for the header

Date: 2026-12-16. Rulings 1701–1716; builder check 1721–1745 (§3); built 1750a… (§4).

## 1. Why

The header band is the first thing a family sees, and its lower edge is always a straight
line. Site builders now let the owner shape that edge where the band meets the page: a soft
curve, a slant or a wave. The 2026 design round-ups count such organic shapes among the
ways to make a plain site feel made by hand. For a family club this is a cheap way to look
friendlier without another colour or picture.

The edge is a look setting like the corners or the pattern. The club chooses it in the
editor. It travels with a saved style, a planned look, an earlier look, a look code and a
preview link, and «Try a new look» can draw it.

## 2. Rulings

- **1701 – The choice.** A new look setting, «Edge of the header», has four values:
  - **Straight**: the default, as today.
  - **Curve**: one shallow arc, lowest in the middle.
  - **Slant**: lower at the right than at the left. The app is only written left to right
    (1730).
  - **Wave**: a row of soft waves.

  In the editor it sits in «Shapes and header», right after the pattern.
- **1702 – Only with the header in the club colour.** A light header is nearly the colour of
  the page, so a shape would show only as its thin line. So:
  - With the light header the edge is straight whatever is stored.
  - The stored value is kept and nothing normalises it, so switching to the club colour later
    brings the choice back.
  - The field's help says «Seen with the header in the club colour.».

  The effective edge is decided once, in `theme_from`:
  `Theme.edge = appearance.edge if appearance.header == "colour" and appearance.edge in
  Appearance.Edge.values else "straight"`.

  Look codes, saved styles, planned looks and earlier looks keep the stored value, not the
  effective one (1737).
- **1703 – Where it shows.** The edge shows on the families' pages on screen and in the
  editor's page previews. Everywhere else it is straight:
  - print;
  - emails;
  - the poster, the programme, the share picture, the link card and the manifest;
  - forced colours, where the browser draws its own plain boxes;
  - the 500 page, which links only site.css.

  The edge is CSS only. It is never in `Theme.css`, `theme_css` or `page_css`, since the
  programme and the poster use `css_for_mode` (1734).
- **1704 – What follows the header.** The band's text does not move. The shape takes a depth
  `--edge` (1rem on a phone, 1.75rem from 48rem) out of extra bottom padding on the band:
  `padding-bottom: calc(1rem + var(--edge))`.

  What comes right after the band is drawn up under it by that depth, so the cut-away parts
  show it rather than a strip of page. What comes right after the band depends on the page:
  - **The notice band, when there is one.** Its top padding grows by the depth, so its text
    stays where it was.
  - **The cover band or large cover, on the home page with no notice.** It keeps its height,
    and the band covers at most the depth of its top.
  - **Main, directly.** The cut-away parts show the page, and nothing is drawn up.

  With a notice, the cover follows the notice and is not drawn up. The «beside» cover is
  inside the welcome card and is not affected. The header gets `position: relative;
  z-index: 1`, so it paints over what is drawn up (1729).
- **1705 – Nothing that matters is clipped.** The brand, the logo and the focus ring stay in
  the straight part, inside the bottom padding. The pattern follows the shape, because the
  mask clips the band and its `::before` together.
- **1706 – Its own sheet.** The rules live in `signups/static/signups/edge.css`, beside
  cover.css, because site.css is pinned byte for byte (1721).
  - **Where it is linked.** In `base.html`, between `{% block scripts %}{% endblock %}` and
    `{% block motion %}`, only when the effective edge is not straight. So it comes after
    cover.css and before the motion sheet (Ruling 642). It is linked in the editor's page
    previews too. No new block is added.
  - **The class.** The header gets the class `edge-curve`, `edge-slant` or `edge-wave` under
    the same condition.
  - **The straight edge.** With the straight edge, every page's HTML is byte for byte as
    before.
  - **Guards.** Every rule sits inside `@media screen` and inside the
    `@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x)))` guard that the
    pattern uses, so a browser without masks gets neither the padding nor the shape.
  - **Forced colours.** A `@media (forced-colors: active)` block takes the mask off
    (`-webkit-mask: none; mask: none`), which leaves the band straight. The padding and the
    pull-up stay, which is harmless when every surface is the system's own colour. The
    sheet does not gate on `forced-colors: none`: a browser without the feature would then
    never show the edge (Ruling 1746, from round 62's builder check 1824).
  - **Size.** At most 1,600 bytes.
- **1707 – How each is drawn.** All three shapes are a two-layer mask on the header, prefixed
  and unprefixed as in site.css. The first layer is solid over the top `100% - var(--edge)`,
  plus 1px of overlap against seams. The second is a shape tile of the depth's height at the
  foot. The tiles are SVG files in `theming/static/theming/edges/`:
  - `curve.svg` and `slant.svg` are stretched to the band's width
    (`preserveAspectRatio="none"`).
  - `wave.svg` repeats across, four depths wide.

  The band's thin bottom line would be cut, so a shape drops it (`border-bottom: 0`).
- **1708 – The look code, version 2.**
  - The look code gets a fourteenth value, the edge, at the end after `dark_mode`: for
    example `look2/…/follow/straight`.
  - A `look1/` code with thirteen values is still read, as a look with the straight edge.
  - From now on codes are written as `look2/`.
  - A `look3/` code is refused with the same message, and so is a `look2/` code without
    fourteen values.
  - `look_code.py` and `look-code.js` change alike.
  - Ruling 860 promised this path. The tests that pin codes are updated (1726).
- **1709 – Stored looks.**
  - `StoredLook.edge` is `CharField(max_length=10, default="straight")` with no choices,
    like the other stored fields.
  - Saved styles, planned looks and earlier looks keep the edge as they keep the pattern.
    Those saved before have the straight edge.
  - The saved-style and earlier-look buttons in the editor carry `data-edge`, so applying one
    sets the edge (1725).
  - A preview link made before still opens, with the straight edge, since its signed code is
    `look1/`.
- **1710 – Try a new look.**
  - The edge joins «Shapes and header», after the pattern in `GROUPS.shapes`.
  - A press draws a shaped edge about half the time, and only with the club-colour header.
    Otherwise it draws straight.
  - The «new as seen» check counts the edge as straight under a light header.
  - Back undoes the edge with the rest.
  - look-mix.js may grow to 5,500 bytes for this, and the cap is raised in the test.
- **1711 – Ready-made styles.** They set only their seven fields, so pressing one leaves the
  edge alone, as it leaves the pattern. After a ready-made style's name, an earlier look
  counts the edge as it counts the pattern (`_NOT_IN_A_STYLE`).
- **1712 – The editor's previews.** The three home previews and the session preview show
  the edge as it would be. The editor's script sends `edge` with the other look fields, and
  `preview_appearance` reads it through `_CHOICES`. The email preview gets the value but draws
  nothing, as an email has no header band.
- **1713 – Accessibility.**
  - The shape is decoration: no text, nothing to focus, nothing for a screen reader.
  - The header's text keeps its 4.5:1, since it does not move onto a new colour.
  - Nothing moves, so reduced motion needs no rule.
  - Keyboard focus on the brand with a wave must not be clipped. A test or the browser check
    shows it.
- **1714 – The German.** The main session writes it after the code lands:
  - «Rand der Kopfzeile»;
  - «Gerade», «Bogen», «Schräg», «Welle»;
  - the help «Nur sichtbar, wenn die Kopfzeile in der Vereinsfarbe ist.»;
  - the earlier-look labels (1725).
- **1715 – Migrations.** One theming migration, with an `AddField` on `Appearance` and one on
  each of the three stored-look models. It is numbered after round 59's, so this round
  starts from the branch once round 59 has landed.
- **1716 – Out of scope.** A shaped edge for the footer or the cards, an edge chosen per page,
  and other shapes. Four shapes cover the trend; more would be noise.

## 3. Builder check (folded in)

- **1721 – site.css is byte-pinned.** test_cover_style and test_month_overview pin it, so
  every rule lives in edge.css and the header's border is reset there. → 1705, 1706, 1707.
- **1722 – Where the link goes.** In base.html between the two blocks, previews included;
  500.html stays straight. → 1703, 1706.
- **1723 – The form's field order.** `AppearanceForm.Meta.fields` gets "edge" right after
  "dark_mode", before "month_overview", because ten tests assert
  `fields[:len(LOOK)] == LOOK`. Test look dicts with 13 keys (for example `OLD` in
  test_pattern_band) gain an "edge" key where `normalise_look` or `record_earlier_look` index
  them.
- **1724 – Models.** An `Appearance.Edge` TextChoices and the `edge` field after `pattern`;
  `StoredLook.edge` without choices. → 1709, 1715.
- **1725 – The editor's lists.** These must name the edge:
  - `admin.py`: `_CHOICES`, `_DIFFERENCES` (labels «Straight edge», «Curved edge», «Slanted
    edge», «Wavy edge», each `pgettext_lazy("earlier look", …)`), `_NOT_IN_A_STYLE` and its
    docstrings, and the «Shapes and header» fieldset.
  - `change_form.html`: `data-edge` on the saved-style and earlier-look buttons.

  The ready-made buttons carry only their own fields. → 1711.
- **1726 – Look code.**
  - The code: `look_code.py` (`PREFIX`, the count check, the "thirteen" message and comments)
    and `look-code.js` (lines 16 and 22).
  - Tests that pin codes: test_look_code (several lines; its `look2/` refusal case becomes
    `look3/`), test_look_on_a_phone, test_month_overview and test_cover_style.
  - Round trips cover look1 read as straight, and look2.
- **1727 – Preview links.** The tokens hold the code string, so reading look1 keeps them
  working. The comments in look_preview.py and theme.py that say "thirteen" are updated.
- **1728 – The theme.** `Theme.edge` defaults to "straight". The header class and the link
  are added only when it is not straight.
- **1729 – Stacking.** The header gets `position: relative; z-index: 1`, and the cover keeps
  its height. The pull-up `.cover-tall + main .welcome-over-cover` (cover.css) is left
  untouched. Padding and pull-up go inside the mask guard. → 1704, 1706.
- **1730 – No right to left.** `LANGUAGES` is de and en, and there is no `dir=` anywhere, so
  the mirror is dropped. → 1701.
- **1731 – Forced colours, print and motion.** → 1703, 1713.
- **1732 – appearance-admin.js.** "edge" in `looks` costs about 8 bytes, and the file is
  16,604 of 16,700 after Ruling 1347. No editor notes go in JS.
- **1733 – look-mix.js.** 5,290 of 5,400 bytes. → 1710's cap of 5,500.
- **1734 – Never in `Theme.css`.** → 1703.
- **1735 – Look code version.** Ruling 860 promised look2. → 1708.
- **1736, 1737 – Stored values.** A ready-made style does not touch the edge, and the stored
  values are what is written. → 1702, 1711.
- **1738 – Placement in base.html.** → 1706.
- **1739 – The new static folder `theming/edges/`.** Check test_pattern_tiles, and that
  static collection picks the folder up.
- **1740 – Previews.** The previews render base.html. → 1712.
- **1741 – German.** The label, the choices, the help and the earlier-look labels. → 1714.
- **1742 – Ready-made styles are unchanged.**
- **1743 – Tests, at least these:**
  - the model field and the migration default;
  - the effective edge: light header gives straight, colour gives the stored value, an
    unknown value gives straight;
  - look2 written, look1 read, a wrong count refused, look3 refused;
  - the edge.css cap, every rule inside `@media screen`, and the `forced-colors: active`
    block that takes the mask off (1746);
  - the link and the class present only when the edge is not straight, otherwise the page
    byte for byte as before;
  - the previews include the edge;
  - round trips for a saved style, an earlier look and a plan;
  - the earlier-look labels and the `data-edge` buttons.
- **1744 – Order of merging.** After round 59, whose pattern or background values and
  `_DIFFERENCES` entries come first. → 1715.
- **1745 – Pinned help.** Pin the new help text exactly, full stop included.
- **1746 – No `forced-colors: none` gate (amends 1706).** Round 62's builder check (1824)
  found that a browser without the `forced-colors` feature makes `(forced-colors: none)`
  false. The rules therefore sit in `@media screen`, and a `forced-colors: active` block
  removes the mask. The test in 1743 checks that block instead of the gate.

## 4. What was built (Rulings 1750a–1750p)

**Files.** `theming/models.py` (`Appearance.Edge`, `Appearance.edge`, `StoredLook.edge`,
`LOOK` with the edge fourteenth); `theming/migrations/0025_edge.py` (new); `theming/forms.py`;
`theming/theme.py` (`Theme.edge`, `edge_of`); `theming/look_code.py`, `look_preview.py` and
`static/theming/look-code.js` (look2); `theming/admin.py` (fieldset, `_CHOICES`,
`_DIFFERENCES`, `_NOT_IN_A_STYLE`); the editor's `change_form.html` (`data-edge`);
`static/theming/appearance-admin.js` and `look-mix.js`; `signups/templates/signups/base.html`
(the class and the link); `signups/static/signups/edge.css` (new, 1,526 of its 1,600 bytes);
`theming/static/theming/edges/curve.svg`, `slant.svg` and `wave.svg` (new); `README.md`;
`tests/test_header_edge.py` (new) and the re-pinned tests named below. site.css, cover.css,
the ready-made styles, `Theme.css` and the emails are unchanged.

**Tests** (`tests/test_header_edge.py`, 93). The field, its four choices, label and pinned
help; its place in the model, in `LOOK` and in the form; the stored looks without choices;
the migration's four `AddField`s, no missing migration, and a real migration from 0024 that
reads old rows as straight. The effective edge: light is straight, the club colour wears the
stored value, an unknown value or header is straight, the stored value survives the light
header, a plan and a preview wear their own. The editor saves it and a style keeps it, an
unknown value is refused, a plan copies it, an earlier look keeps it, an unknown stored
value loads. look2 written with the edge last and the stored value, no code for an unknown
edge, round trips, look1 read as straight and written back as look2, wrong counts and
look0/look3 refused, a look1 preview link opens straight. The page: with the straight edge
the home page, a session page, privacy, «My sign-ups», a manage page, a 404 and the editor's
previews are byte for byte what the round-60 base.html renders, for four straight looks;
the class and the sheet only with a shape and the club-colour header, the sheet after
cover.css and before the motion sheet; the editor's previews (all three frames) and a phone
preview wear the edge; the 500 page, the poster and the programme stay straight; emails,
the manifest, the share picture and the link card are the same bytes with and without it;
the look's CSS is unchanged. edge.css: the cap, every rule inside `@media screen` and the
mask guard, no print, `!important`, animation or left/right word, the depth, the band's
padding and stacking, the pull-ups, the two-layer mask (prefixed first), each shape's tile,
the URLs found by the static finders, the forced-colours block. The tiles: three files, each
under 300 bytes, one path, no script or link, stretched or four depths wide, served as SVG.
The editor: the earlier-look labels and their context, a row that differs in the edge, the
edge after a ready-made style's name, an unknown stored edge, ready-made buttons without
`data-edge` and a saved style's with it, the script's `looks` line, length and hash,
look-mix.js's group and cap. `tests/test_look_mix.py`: five new tests (a light header draws
straight; a coloured one every shape, straight about half the time and a sixth each for the
shapes; an edge under a light header is no new look; a kept «Shapes and header» keeps the
edge; Back undoes the edge, its own `change` event included).

**English msgids.** Without context: "Edge of the header"; "Seen with the header in the
club colour."; "Straight"; "Curve"; "Slant"; "Wave". With msgctxt "earlier look":
"Straight edge"; "Curved edge"; "Slanted edge"; "Wavy edge". Each has a Translators comment.

- **1750a – The look code came into task 1.** `LOOK`'s fourteenth value changes the look
  code, the editor's post and the buttons at once: `look_code` reads every `LOOK` value, the
  admin form takes its fields from the fieldsets (without «Shapes and header» naming the
  edge a post would drop it), and the button tests are built from `LOOK`. So plan task 3.1,
  the fieldset entry and `data-edge` on the saved-style and earlier-look buttons landed with
  the field, and the tests that pinned thirteen values were re-pinned there: the `LOOK`
  tuples, the look dicts (Ruling 1723), the «Shapes and header» lists, the field orders, the
  `data-` count (14), the migration field lists of 0015 and 0021, and the codes in
  test_look_code, test_look_on_a_phone, test_cover_style, test_month_overview and
  test_soft_glow.
- **1750b – `edge_of`.** The effective edge is one function in theme.py, beside
  `cover_style_of`; `theme_from` calls it, so the pages, the plans and the previews share it.
- **1750c – The migration** is `0025_edge`, after `0024_background_glow`: the field with its
  choices, label and help on `Appearance`, and `default="straight", max_length=10` on the
  three stored looks.
- **1750d – Reading look1.** Python and JS append "straight" to a `look1/` code's values and
  then check the count, so a look1 code with twelve or fourteen values is refused like any
  wrong count; `look0/` and `look3/` get the version message. look-code.js is 3,679 of its
  3,700 bytes, its cap unchanged. test_cover_style and test_month_overview keep their look1
  paste codes, which still read; the codes they expect to be written are look2.
- **1750e – The choices' words** are plain `_()` with Translators comments, like the
  pattern's; only the earlier-look labels have a context (1725).
- **1750f – `_CHOICES`** got the edge with the page (task 2), since the editor's previews
  are the first place it shows; an unknown value in a preview keeps the saved edge, like
  the other fields.
- **1750g – The mask.** The solid layer is written once, on `.site-header`; each shape sets
  only `--edge-shape` (its tile, place and size). The tiles sit at `bottom`, centred, so the
  sheet has no left or right word (1730). The curve is one quadratic arc, its lowest point
  the full depth in the middle; the slant is a triangle, the full depth at the right and
  none at the left; the wave is one soft wave per tile (crest at the top, trough at the
  full depth), repeated with `repeat-x` from the middle. The files are 162, 155 and 139
  bytes, black on the root `svg`.
- **1750h – Forced colours.** Besides taking the mask off (1746), the block puts the band's
  1px bottom line back (`border-bottom: 1px solid`), so the band ends as it does without an
  edge. The padding and the pull-ups stay (1706).
- **1750i – The condition in base.html** is `theme.edge and theme.edge != "straight"`, for
  the class and for the link; `Theme.edge` is already the effective edge, so it needs no
  look at the header.
- **1750j – appearance-admin.js** is 16,614 of its 16,700 bytes: "edge" after "pattern" in
  `looks` and "the other six" made "the other seven" in the comment above it. Nothing else
  was shortened. Its length and hash are re-pinned in test_own_styles, test_card_style,
  test_motion and test_editor_sections, and the `looks` line in ten more test files.
- **1750k – look-mix.js** is 5,491 of its new 5,500 bytes. The pattern's draw became a
  helper, `half(name, off, on)`: one of the values other than `off` half the time, always
  one when the select lacks `off`, and `off` when `on` is false or nothing else is offered.
  The pattern calls it as before, with the same random numbers and the same results; the
  edge calls it with `look.header == "colour"` after the header is drawn. The «new as seen»
  check reads an edge under a light header as straight. Back needed nothing: a press keeps
  every field of its free groups. In test_look_mix `NINE` is now `TEN`, `CURRENT` has the
  straight edge and the cap test says 5,500.
- **1750l – Earlier looks compare the stored edge,** like every stored field: a row that
  differs from the others only in an edge under a light header is named by its edge,
  though the pages look alike. One rule for all stored values (1702, 1737).
- **1750m – The README** has an **Edge of the header** item after **Pattern**; the lists
  of what a style and a code keep name the edge; the code example is look2, and look1 codes
  are said to still work, straight.
- **1750n – The browser check** (Chromium, port 8626, the demo data; the home page at
  390×844 and 1280×900, light and dark; straight and each shape with neither, a notice, the
  cover band and the large cover: 64 runs; plus a session page with confetti and a notice,
  the light header with a stored slant, and the editor):
  - `.brand` y is 16 px in every run with the club-colour header, straight or shaped (20 px
    with the light header, unchanged by the edge).
  - The band is 77 px straight (76 + its 1px line); with a shape 92 px on the phone
    (padding 32 = 16 + 16) and 104 px wide (padding 44 = 16 + 28).
  - With a notice it starts at 76 instead of 77 and its text is at 101.6 (phone) and 113.6
    (wide) instead of 86.6: the same distance below the shape's lowest point as it was
    below the straight band.
  - A cover starts at 76 instead of 77 with its height unchanged (band 128 and 320, large
    234 and 544), so the shape covers at most its top 16 or 28 px; what follows it is 1 px
    higher than with the straight edge.
  - With neither, main starts at 92 or 104 instead of 77.
  - Nothing scrolls sideways: `scrollWidth` equals `innerWidth` in every run.
  - The first Tab focuses the brand; its ring (3px, offset 2px) ends 11 px above the shape
    with every shape (12 px above the line when straight), so it is never clipped.
  - axe-core (WCAG 2.0/2.1 A and AA, best practice): no violation in any run, nor on the
    editor's edge row.
  - Print and emulated forced colours: no mask; forced colours draw the 1px line.
  - The editor: the label, the help and the four options in «Shapes and header» after the
    pattern; each choice reloads the three previews with it (the class and the sheet in the
    light and dark ones), straight drops both. «Try a new look» with colours and letters
    kept, twelve presses: no shape under a light header, straight, curve and slant under the
    club colour; twelve Backs brought the start look back exactly.
- **1750o – Rebased** onto the main line after rounds 63, 60's review and the reviews of
  rounds 49 and 53, without conflicts; round 63's `dates.css` and this round's sheet do not
  meet.
- **1750p – Not done here.** The German (1714) is the main session's; no `makemessages` or
  `compilemessages` was run and `locale/` is untouched. `docs/test-tour.md` is unchanged:
  the plan does not ask for a step.

## 5. The German (Ruling 1760)

- **Ruling 1760 — the words in German.** The field reads «Rand der Kopfzeile», with the help
  «Sichtbar bei der Kopfzeile in Vereinsfarbe.» (the choice it depends on is «Kopfzeile in
  Vereinsfarbe»). The shapes are nouns, as an organiser would name them: «Gerade», «Bogen»,
  «Schräge», «Welle». An earlier look names its edge with an adjective, beside «Kopfzeile in
  Vereinsfarbe»: «Gerader Rand», «Gebogener Rand», «Schräger Rand», «Gewellter Rand».
  `tests/test_german_round61.py` pins them all, and was red before the catalogue had them.

## 6. Code review (Rulings 1761–1764)

The review of the round's diff found no wrong behaviour: light headers stay straight, look
codes read `look1/` and write `look2/`, stored looks keep the edge, the shuffle and Back
round-trip it, the previews follow, nothing scrolls sideways, the wave shows no seams at
device pixel ratios 0.67 to 2.2, forced colours and print are straight, and axe finds nothing.
It found two gaps in the tests.

- **1761 — the tiles' shapes are pinned.** The tile tests checked a tile's root, size and fill
  but not its path, so a curve arched upward, a slant lower at the left (against 1701) or a
  flat wave passed. `test_each_tile_draws_its_own_shape` pins each path's `d`, with the
  geometry it means in a comment; it fails on the reviewer's three wrong tiles.
- **1762 — what follows the band, on the page.** The pull-up rules are adjacent-sibling
  selectors, so they work only when the notice, or else the cover, comes right after the
  header. `test_the_notice_or_the_cover_follows_the_band_directly` renders the home page with
  each shape, first with a notice, then with a band cover and a large cover and no notice;
  it fails when anything is rendered between.
- **1763 — a migration check failed once.** `test_models_need_no_further_migration` failed
  once while another full suite ran at the same time, and never again. Not this round's
  doing; noted.
- **1764 — the band in dark mode: accepted.** In dark mode the club-colour band stands only
  1.2–1.5:1 against the page for typical colours, so a shape is quieter there. It is
  decoration (WCAG 1.4.11 does not apply), the tint still shows it, and the light header,
  which is the case 1702 keeps straight, is quieter still (1.1:1).
