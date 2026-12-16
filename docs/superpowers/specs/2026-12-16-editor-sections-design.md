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
