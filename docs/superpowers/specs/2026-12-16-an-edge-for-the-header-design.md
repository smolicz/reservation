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
