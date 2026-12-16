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

## 8. Builder check (read-only) and what it settles

The builder read the code (round 27 merged, rounds 28 and 29 not yet) and measured the
running site with the rule injected. Where this section differs from the rulings above,
it binds.

- **8.1 Where the rule goes (amends 338, 339).** `css_for_mode` also feeds the programme
  and the poster, which size their text in `rem`, so the rule must not live there
  unconditionally. `Theme` gains `text_size` (set in `theme_from`, unknown values read as
  `standard`). `Theme.css` puts `html{font-size:112.5%}` between the base `:root{…}` and
  the first `@media`. `css_for_mode` gains a keyword `text=False`; with `text=True` it
  appends the rule after its `:root{…}`. Callers that pass `text=True`: the members'
  pages when dark mode is off (`theming/context.py`) and the two editor previews. The
  programme and the poster keep the default and never grow. Tests cover the dark-off
  page and a programme and a poster rendered with Larger text.
- **8.2 The 500 page** is a static page with its own colours and no theme; it keeps its
  size. 404 and 403 extend the base page and follow the setting.
- **8.3 What does not scale.** The logo in the header (40px), the welcome logo, the
  pattern tiles and the 44px minimum heights stay as they are; text and padding grow
  past the minimums. One mismatch is fixed: the steppers' buttons become
  `width:3rem; min-height:3rem; height:3rem` (48px at the usual size, as today), so they
  match the number box's `3rem` at 18px too.
- **8.4 Cards may show fewer columns.** The cards' minimum width is in `rem` and grows
  with the text, while the breakpoints follow the screen. With Larger text, between
  about 592 and 666 px the cards show one column where Standard shows two, and at
  880 px two where Standard shows three. This is accepted: larger text needs wider
  cards. Nothing scrolls sideways (measured at 320, 390, 592, 640, 700, 880 and
  1280 px).
- **8.5 `sizes` stays.** Lengths in `sizes` resolve against the browser's initial size,
  like the media queries, so the picture choice is unchanged by this round.
- **8.6 Print.** Members' pages print with the larger root too; members who need larger
  text want it on paper as well. (The programme and poster are unaffected, 8.1.)
- **8.7 Order (amends 337, 341).** `LOOK` gets `text_size` right after `layout`, so the
  editor shows Layout, Text size, Dark mode. The script's `looks` array gets
  `"text_size"` right after `"layout"`. `_CHOICES` gets the two values. The earlier-look
  buttons carry `data-text_size`; the ready-made style buttons do not.
- **8.8 First steps (reverses part of 341).** Changing the text size counts toward "make it
  look like your club", like the layout and dark mode do. No special case.
- **8.9 Caps.** If the script exceeds its cap after rounds 28 and 29, raise it in
  1024-byte steps.
- **8.10 Nothing to do** for the theme cache, view transitions, forced colours, the
  manifest and the icons.
- **8.11 README.** A **Text size** bullet after **Layout of the home page**.

## 9. After the review (rounds 29, 30 and 33 together)

- **Ruling 440 — category labels wrap.** The labels were printed with nothing between them
  and the «·» came from CSS, so three or four names made one unbreakable run: with Larger
  text the session page and the list scrolled sideways at 320–390 px (scroll width up to
  412), and the cards clipped (with Standard text already at 320–360 px). Now a space
  sits between the labels (the separator's padding becomes `0 .4em 0 .15em`, so it looks
  the same), `.facts dl` gets `grid-template-columns: minmax(0, 1fr)`, and
  `.facts dd > span, .meta > span` get `min-width: 0`, so one long word cannot push the
  facts off the screen either. Checked with four categories at 320, 360, 375, 390, 700
  and 1280 px, list and cards, Standard and Larger: no sideways scroll, nothing clipped.
- **Ruling 441 — the whole-club line on the category card.** Round 33's Ruling 384 asked for
  «a second, smaller line»; the line uses the site's `hint` style, which is muted but the
  body size. It stays so: «smaller» is read as «quieter», and with Larger text chosen for
  older members a smaller line would work against the choice.
- **Ruling 442 — the category feed's cap.** The category feed filters by category before
  the 500-session cap, not after; above 500 sessions this gives the fuller feed. Kept.
