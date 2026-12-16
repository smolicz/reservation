# Round 36: the Appearance editor in sections

Status: spec. Rulings 420–429. No questions were asked; every open point is decided
below as a ruling. Built last of rounds 31–36, because rounds 31, 32 and 34 each add
fields to `AppearanceAdmin.get_fieldsets`, and this round regroups them.

## 1. Why

Round 1 put the club's look in one block. Since then rounds 23, 25, 27, 28, 30, 31 and 32
have added fields, so the first block of the Appearance page now holds about twenty
controls under no heading: the club's name sits after eleven look settings, the logo
after the dark mode. NN/g recommends splitting a long form into sections of related
fields with descriptive headings so people deal with one topic at a time; the W3C's forms
tutorial groups related controls with `<fieldset>` and `<legend>`; a common rule of
thumb is six items or fewer per section.

## 2. The sections

In this order (names in English; German in Ruling 428):

| Section | Fields |
|---|---|
| **Your club** | club name, logo (current, upload, remove), logo alone (round 31), welcome text, home-screen icons |
| **Colours** | club colour, second colour, background, dark mode |
| **Letters** | font, font for headings, text size |
| **Shapes and header** | corners, header, header pattern |
| **Home page** | layout |
| **Cover picture** | as today |
| **Contact** | as round 32 left it |
| **Your styles** | as round 34 left it |

## 3. Rulings

- **Ruling 420 — the club first.** «Your club» comes first: the club's name is the first
  of the first steps, and a name and logo are what most organisers set before any colour.
- **Ruling 421 — one heading per section.** Django's own fieldset headings (a `<fieldset>`
  with a heading inside its `<legend>`), no collapsing: every field stays visible, so the
  previews never change because of a field the organiser cannot see.
- **Ruling 422 — the look's order is kept inside sections.** The fields of `LOOK` keep
  their relative order where they share a section; `Meta.fields` keeps `LOOK` first.
  Only the fieldsets change, not the model, the form's field order or the script.
- **Ruling 423 — Home page.** «Home page» holds only the layout for now; it stays its own
  section because the cover picture, which follows, is also about the home page, and
  later home-page settings belong there.
- **Ruling 424 — a short line under some headings.** «Colours»: «Buttons and links use the
  club colour; the second colour marks dates and the chosen category.» No line under the
  others: their help texts already explain each field.
- **Ruling 425 — viewing only.** A user who may only view the page sees the same sections
  with the read-only values; a section with nothing to show (no logo, no cover, no
  styles) is left out, as the cover section is today.
- **Ruling 426 — a jump row.** None. The sections are few, the previews are beside the
  form on a wide screen, and a jump row would be one more thing to keep in step.
- **Ruling 427 — the script.** `appearance-admin.js` finds fields by name, not by place;
  this round does not change it. The browser check proves the previews and the
  suggestions (logo colours, second colours) still work.
- **Ruling 428 — German.** «Ihr Verein», «Farben», «Schrift», «Formen und Kopfzeile»,
  «Startseite»; the Colours line: «Schaltflächen und Links haben die Vereinsfarbe; die
  zweite Farbe hebt die Daten und die gewählte Kategorie hervor.»
- **Ruling 429 — tests that pin the order.** Tests that pin the sequence of the editor's
  fields in the page change deliberately, each to the new order, in the same commit.

## 4. Tests

- The fieldsets for an editor with and without logo, cover and styles: the headings and
  fields in order.
- The view-only page: the same headings, empty sections left out.
- Every form field appears exactly once in the fieldsets.
- The Colours line.
- German.

## 5. Out of scope

- Collapsing sections, tabs, a jump row, a wizard.
- Moving fields between the model's or the form's order.

## 6. Builder check (binds; overrides §2–§5 where they differ)

A read-only check against the code after rounds 31, 32 and 34. The premise of Ruling 426
was wrong: the previews are not beside the form but below all its fields
(`after_field_sets`), so eight headed sections would push them further down. The
rulings below fix that too.

- **Ruling 445 — the previews beside the form on a wide screen (replaces 426).** The
  template's `field_sets` block wraps the fieldsets and the preview section in
  `<div class="appearance-editor">` (the fieldsets in `<div class="appearance-fields">`);
  `after_field_sets` no longer holds the previews. From `min-width: 1400px` the wrapper is
  a two-column grid (`minmax(0, 1fr) minmax(26rem, 1fr)`, gap 2rem, `align-items:
  start`) and the preview section is `position: sticky; top: 1rem; max-block-size:
  calc(100vh - 2rem); overflow: auto`, so a change and its preview are in view together,
  as in site builders' editors. Narrower, the previews stay below.
- **Ruling 446 — a way down on narrow screens.** Above the first section, a link «See the
  previews» to `#appearance-previews-heading`, shown only below 1400 px.
- **Ruling 447 — headings.** Django 5.2 renders each named fieldset as
  `<fieldset aria-labelledby>` with an `<h2 class="fieldset-heading">` (no legend);
  that is the markup (amends 421). The first section gets a heading and a label it does
  not have today.
- **Ruling 448 — the order in «Your club».** `club_name`, the logo's fields (`current_logo`,
  `logo_upload`, `remove_logo` as today per state), `logo_alone`, `home_screen_icons`,
  `welcome_text` (the icons show the saved logo and name, so they follow them).
- **Ruling 449 — no Colours line (replaces 424).** The second colour's help already says
  what the line would; a screen reader would hear it twice. No section has a
  description.
- **Ruling 450 — the form's order.** `ModelAdmin.get_form` builds the editor's form from
  the fieldsets, so the form's field order follows the new sections; `Meta.fields` keeps
  `LOOK` first (amends 422 and §5). `clean()` reads the fonts, which stay in order.
- **Ruling 451 — viewing only.** Both branches of `get_fieldsets` build the same sections;
  a viewer's lists never name a form-only field. Left out for viewers: Cover picture
  without a cover, Your styles always (as today). Contact stays (it shows «-»).
- **Ruling 452 — the script.** It finds fields by name and anchors its suggestion rows to
  the colour inputs, which stay together in Colours; it is not changed (Ruling 427
  stands). The logo's colour suggestions therefore show under the club colour, as today.
- **Ruling 453 — German.** «Ihr Verein», «Farben», «Schrift», «Formen und Kopfzeile»;
  «Startseite» and the rest exist; «Vorschau ansehen» for the link of Ruling 446.

Tests that change (Ruling 429): the field-order slices in `test_appearance_admin.py`
(pattern follows header), `test_dark_mode_editor.py`, `test_text_size.py`,
`test_heading_font.py`, `test_picture_cards.py`, `test_logo_alone.py` (editor and
viewer orders), `test_home_screen.py` (the comment), `test_reach_the_club.py` (fieldset
indexes) and `test_own_styles.py` (the list of section names).

## 7. German

- **Ruling 527 — «Schriften».** The section «Letters» is «Schriften» in German, the
  plural, because its first field is already called «Schrift»; the others are «Ihr
  Verein», «Farben», «Formen und Kopfzeile», and the link «Vorschau ansehen». The
  existing «Startseite», «Titelbild», «Kontakt» and «Eigene Vorlagen» are reused.

## 8. Review

- **Ruling 550 — the colour box beside the previews.** From 1400px the club colour's
  row shares half the page with the label and the picker; Django's 20em text box left
  the picker cut off by Django's `overflow: hidden` up to about 1465px (23px of 48px at
  1400px). In the wide layout the box is 9em (a colour code needs seven characters);
  measured at 1400, 1440, 1480 and 1600px the picker ends 128px or more inside its row.
