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

## 6. Builder check (binds; overrides §2–§4 where they differ)

A read-only check against the code after round 30. Each point below is a ruling.

- **Ruling 398 — a blank name means no style.** `save_style_as` is optional. A blank name,
  or one made only of spaces, saves no style and raises no error (this replaces "refused"
  in Ruling 396). A typed name has its inner runs of spaces collapsed to one *before* the
  40-character check, and is stored collapsed.
- **Ruling 399 — where it happens.** The limit check lives in `AppearanceForm.clean()`
  (both fields are cleaned by then); its error attaches to `save_style_as`. Removing and
  saving happen in `AppearanceAdmin.save_model`, after the Appearance is saved, from the
  saved object's look (so the cleaned values), inside the change view's transaction, with
  `update_or_create(name_key=…, defaults=…)`. The logic sits in one form method the admin
  calls, so it can be tested without the admin. `SavedStyle.save()` normalises the look
  as `EarlierLook.save()` does, through one shared helper, not a fourth copy, and sets
  `name_key`.
- **Ruling 400 — the row.** Inside `<section id="appearance-presets">`, after the
  ready-made row and before **Recently used**, guarded by `saved_styles and
  has_change_permission`, with its own `<h3>` and `role="group" aria-labelledby`, like
  **Recently used**. A button is the earlier-look button without the date: class
  `appearance-preset`, the same eleven `data-*` attributes, the name in
  `.appearance-preset-label`, a decorative swatch from the *normalised* colours (none if
  a stored colour is not valid). `appearance-admin.js` is not changed in this round.
- **Ruling 401 — the fieldset.** `get_fieldsets` appends a fieldset **Your styles** only
  in its may-change branch; `remove_styles` is listed only when a style exists. A
  view-only user's fieldsets name neither field (else the view-only page fails).
  `remove_styles` is a `ModelMultipleChoiceField` with tick boxes; its queryset is set
  per form.
- **Ruling 402 — key and order.** `name_key = " ".join(name.split()).casefold()`,
  `max_length=120` (case-folding can lengthen a name: «ß» becomes «ss», so «Straße» and
  «Strasse» are one style — accepted). `saved_at` is set when a style is created and never
  on a replacement; ordering `["saved_at", "id"]`.
- **Ruling 403 — tick and retype.** Ticking a style *and* typing its name in one submit
  removes it and saves the name anew, in last place; the limit counts it as new.
- **Ruling 404 — naming earlier looks.** A style names an earlier look when all eleven
  look fields are equal after normalising (accent and second colour as hex, the heading
  font in its one spelling, the rest as stored). If several match, the first in place
  wins. The label is the name alone. An earlier look without a valid colour is not
  compared, as with the ready-made styles. `earlier_looks_for_row` reads the styles once
  per page.
- **Ruling 405 — no cache, no link, one permission.** Styles are read only by the editor,
  never cached. No foreign key to `Appearance` (like `EarlierLook`). Who may change the
  appearance may save and remove styles; the `SavedStyle` model permissions are not used.
  The model is not registered in the admin.
- **Ruling 406 — saying what happened.** After a save that stored or removed styles, the
  page shows «Style «%(name)s» saved.» and/or «Style «%(name)s» removed.» (one message
  per style), as the logo messages do.
- **Ruling 407 — long names.** `.appearance-preset-label { overflow-wrap: anywhere; }` and
  `.appearance-preset { max-inline-size: 100%; }` in the editor's own styles, so a
  40-character name without spaces wraps on a phone.

Tests added by this check: a blank and a spaces-only name save the page and create
nothing; a 41-character name without spaces is refused, a name that collapses to 40 is
kept; tick-and-retype goes last; two styles equal to one earlier look, the first names it;
a view-only user sees no style names and no style fields; the script is byte-identical to
before this round; a name `<b>"&` and a stored accent `red;x` are escaped or left out; the
migration depends on round 32's.

## 7. After the build

- **Ruling 443 — what the build settled.** The section comes last, after Contact (Ruling 401
  «appends»; round 36 regroups the page). The messages are success messages, removals
  first. The look fields and their clean-up live in one abstract model, `StoredLook`,
  shared by `EarlierLook` and `SavedStyle`, through one `normalise_look()`; `LOOK` moved to
  `theming/models.py` and `theming.history.LOOK` still works. The name box has no
  `maxlength`, so a name that fits only once its spaces are collapsed is not cut off.
- **Ruling 444 — German.** The ready-made styles are «Vorlagen», so the club's own are
  «Eigene Vorlagen»; «Dieses Erscheinungsbild als Vorlage speichern», «Vorlagen
  entfernen», «Vorlage «Sommer» gespeichert.»

## 8. Review

- **Ruling 524 — the Remove styles boxes are one group.** As for the session's
  categories (Ruling 300): the label carries an id and the boxes sit in
  `role="group" aria-labelledby` it, so a screen reader says «Remove styles» before
  «Summer, checkbox». The group widget and the labelled field moved to
  `signups/groups.py`, shared by both apps.
- **Ruling 525 — never a seventh style.** The count runs in the form's `clean()`, the
  insert later. On PostgreSQL two organisers saving at once could both count five. The
  check now takes the appearance row's lock inside the admin's transaction (SQLite
  already serialises write transactions), and `save_styles` counts once more before
  inserting: a name with no room left is not kept, and the page says «There was no room
  for the style “…”: six styles are kept. Remove one and save it again.»
