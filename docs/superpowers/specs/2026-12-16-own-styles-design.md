# Round 34: your own styles

Status: spec. Rulings 388–397. No questions were asked; every open point is decided
below as a ruling. Built after round 32, because it adds a model and a migration to
`theming` and extends the Appearance form that rounds 30–32 also change.

## 1. Why

The Appearance page offers nine ready-made styles and keeps the last six looks under
**Recently used**. A club that designs its own look ("our summer look", "the Christmas
market look") loses it once six newer changes push it out, and cannot give it a name.
Site builders let people save their own colour and font combinations as named styles
for this reason (Squarespace's site styles keep custom palettes; Canva's brand kits keep
named colour sets). Naming a look also makes the row easier to read than a description
of its parts.

## 2. What the organiser sees

Above the form, after the ready-made styles and before **Recently used**, a row **Your
styles** appears once the club has saved one. Its buttons look like the ready-made ones
(a swatch, split when the style has a second colour, and the name); one click puts the
style into the form and the previews, as the other buttons do.

In the form, a new section **Your styles**:

> **Save this look as a style** — Give it a name, such as «Summer» or «Christmas market».
> It is saved with the look when you save this page and appears under «Your styles» at
> the top. Saving a name you already used replaces that style. Up to six.
>
> **Remove styles** — one tick box per saved style.

## 3. Rulings

- **Ruling 388 — the model.** `theming.SavedStyle`: `name` (up to 40 characters),
  `name_key` (the name case-folded and with spaces collapsed, unique), every field in
  `LOOK` with the same types and defaults as `EarlierLook` (no choices, so a value a later
  version drops still loads), `saved_at`. Ordered by `saved_at`, oldest first, so buttons
  keep their place. Migration after round 32's.
- **Ruling 389 — saving.** The form's `save_style_as` (optional, stripped, 1–40
  characters) stores the look being saved, after the save's own clean-up (normalised
  colours, the heading font's one spelling). A name whose key exists replaces that
  style's look and keeps its place and name spelling as newly typed. The field is
  empty again after saving.
- **Ruling 390 — the limit.** Six styles. Saving a seventh new name is refused with "You
  already have six styles. Remove one to save another." on the field; replacing an
  existing name is always allowed. Removing and saving in the same submit counts the
  removal first.
- **Ruling 391 — removing.** `remove_styles`, a list of tick boxes, one per style, by name.
  Removing never changes the current look.
- **Ruling 392 — the row.** Buttons carry every look field as `data-*` attributes (like
  the earlier-look buttons), so the existing script applies them without change. The name
  is the button's text; the swatch is decorative. The row has its own heading for screen
  readers. Not shown to users who may only view the page.
- **Ruling 393 — names in Recently used.** An earlier look equal to a saved style in every
  look field is labelled with the style's name, before the ready-made names are tried;
  pattern, layout, dark mode and text size never follow it (the style sets them all).
- **Ruling 394 — not part of the look.** Saving or removing a style alone is not a change of
  look: it records no earlier look and does not count for first steps beyond what saving
  the page already counts.
- **Ruling 395 — values a later version drops.** A saved style whose value the form no longer
  offers keeps its button; the script already skips a value the select does not have.
- **Ruling 396 — escaping.** Names are shown escaped everywhere; a name that is only
  spaces is refused like an empty one.
- **Ruling 397 — scope.** The model, the two form fields, the row, the earlier-look names,
  the README and German. No sharing of styles between clubs, no export, no reordering.

## 4. Tests

- Model: key and uniqueness; ordering; defaults; migration order.
- Saving: a new name stores the look as saved (normalised); the same name in other
  capitals replaces it and keeps its place; the seventh is refused, a replacement is
  not; removing and saving in one submit; the field is empty afterwards; blank and
  whitespace-only names refused; 41 characters refused.
- Row: hidden without styles and for view-only users; order; each button's attributes and
  swatch (split with a second colour); escaping.
- Earlier looks: named after a saved style; saved style takes precedence over a preset of
  the same look; nothing follows its name.
- Not a look: saving a style alone records no earlier look.
- German: the section, the field labels and help, the limit message, the row heading.

## 5. Out of scope

- Sharing or exporting styles.
- Reordering or renaming in place (save under the new name and remove the old one).
- Styles for the organiser area.
