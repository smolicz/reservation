# Round 30: larger text for the whole site

Status: spec. Rulings 337–344. No questions were asked; every open point is decided
below as a ruling. Built after round 29, because it adds a field to the look like
rounds 27 and 28.

## 1. Why

Many clubs that use the site are for older people: a seniors' gym class, a lunch club,
a choir. Their members read on phones with small text, and many never change their
browser's text size or do not know how. WCAG asks that text can be resized to 200%
without loss of content (Success Criterion 1.4.4) and that pages reflow at 320 CSS
pixels (1.4.10); both already hold. What is missing is a better *default* for clubs
whose members need it, chosen once by the organiser instead of by every member.

The site's sizes are all in `rem`, so one root size scales the whole members' area:
text, spacing, date tiles, chips and buttons together, with the layout's breakpoints
(in `rem` in media queries, which do not follow the root size) still deciding columns
by the screen's real width.

## 2. What the organiser sees

A new field in the look, after **Layout of the home page**: **Text size**, with
**Standard** (the default) and **Larger**. Help: "Larger makes all text on the members'
pages about an eighth bigger, for clubs with many older members. Members can still zoom
further in their browser." The preview follows at once.

## 3. Rulings

- **Ruling 337 — the field.** `Appearance.text_size`, `CharField(max_length=10)`, choices
  `standard` and `larger` ("Standard", "Larger"), default `standard`. `EarlierLook` gets
  it too, default `standard`. Migration `theming/0012_text_size` after round 28's
  `0011_heading_font`. `LOOK` puts it right after `layout`.
- **Ruling 338 — what it does.** For `larger`, the theme's CSS adds
  `html{font-size:112.5%}` (18px with the usual 16px default, multiplied by whatever
  the member's own browser setting is). For `standard`, nothing is added: the CSS is
  byte-identical to today's. The members' pages, the sent and confirm pages, the manage
  page, the privacy page and the error pages that use the theme follow it.
- **Ruling 339 — what it does not touch.** The organiser area, emails (mail programs
  apply their own sizes), the printed programme and the poster (their sizes are set for
  paper), the share picture, the link card and the icons.
- **Ruling 340 — layouts stay sound.** At 320 px with Larger text, no page scrolls
  sideways and no text is cut off: the list, the cards (one column), the session page
  with the sign-up form and its number steppers, the category row, the header with a
  long club name and a logo. The cards' columns are decided by the screen width as
  today; a test in the browser checks 320, 390 and 1280 px.
- **Ruling 341 — the editor.** Ready-made styles leave it as it is (like layout, pattern
  and dark mode: it is about the members, not about style). The first-steps check does
  not count it. Earlier looks record and restore it; their label says "Larger text" or
  "Standard text size" (context "earlier look") only where the rows differ.
- **Ruling 342 — the preview.** The editor's two page previews are iframes, so the root
  size applies inside them as on the real page. The preview frames keep their width;
  only their content grows.
- **Ruling 343 — nothing else changes size.** No separate heading scale, no line-height
  change: the current line heights are unitless and scale with the text.
- **Ruling 344 — scope.** One field, one migration, one CSS line in the theme, the editor
  field, earlier-look support, the README. No new files.

## 4. Tests

- Model and migration: default `standard`; old rows read as `standard`.
- Theme: `standard` gives byte-identical CSS; `larger` adds exactly
  `html{font-size:112.5%}` once, in the base block (not repeated in the dark block),
  and in `css_for_mode` for the preview; the programme and poster pages do not get it
  (they use their own fixed sizes, checked by rendering them with Larger text).
- Editor: field after the layout, options and help in English; ready-made styles carry
  no `data-text_size`; earlier-look label and restore; first steps unaffected.
- Browser (Ruling 340): with Larger text, `scrollWidth` equals the viewport at 320, 390
  and 1280 px on the home page (list and cards), a session page with the form, the sent
  page and the manage page; and the computed root font size is 18px.
- German: the label, the options, the help and the two earlier-look labels.

## 5. Out of scope

- More than two sizes.
- A size switch for members (browsers have one).
- Larger text in emails or on paper.
