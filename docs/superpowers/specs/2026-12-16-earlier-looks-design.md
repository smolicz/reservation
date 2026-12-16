# Round 16: earlier looks — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

The appearance page invites organisers to play: club colour, background,
font, corners, header style, dark mode, presets, colours from the logo, a
live preview. But every save overwrites the last look for good. An
organiser who tries "Berry" with round corners on a Sunday evening, saves
it to show the committee, and then wants the old green back has to
remember six settings, and the old accent was a hex code picked from the
logo weeks ago. Fear of losing the current look stops people from trying.

Research:
- Shopify's theme editor has no undo for theme settings; a merchant who
  reset them by accident is told there is no built-in way back without a
  backup ([Shopify Community](https://community.shopify.com/t/accidentally-changed-my-website-to-the-default-theme-settings/283386)).
  Only code files have a timeline
  ([Shopify Help](https://help.shopify.com/en/manual/online-store/themes/theme-code/edit-theme-code)).
- Wix saves a version on each edit and restores design and layout from
  "Site History", after a review step
  ([Wix Help](https://support.wix.com/en/article/viewing-and-managing-your-site-history)).
- The appearance page already has the right shape for this: "Ready-made
  styles" are buttons that fill the form and refresh the live preview,
  and nothing is saved until the organiser clicks Save.

## 2. What organisers see

Under "Ready-made styles" a second row, **Recently used**, with up to six
buttons, newest first. Each shows a colour dot in that look's club colour,
the font and header style ("Modern · Club colour"), and when it was last
used ("until 16 Dec, 06:12"). A click fills the form with that look and
refreshes the previews; Save keeps it, leaving the page keeps the current
look. The row is absent when there is no earlier look.

## 3. Rulings

- **Ruling 137 — what a look is.** The six fields `LOOK` in
  `theming/admin.py`: accent, background, font, corners, header,
  dark_mode. Logo, cover, club name and welcome text are content, not
  look: they are not recorded and not restored.
- **Ruling 138 — when a look is recorded.** In `AppearanceAdmin.save_model`,
  before the save, the stored look is read from the database. If any of
  the six differs from the form's values, the stored (outgoing) look is
  recorded as an `EarlierLook` with `used_until = timezone.now()`. Saves
  that change only content record nothing. Saves from code (demo data,
  shell) record nothing: only an organiser's choice is history.
- **Ruling 139 — no duplicates, at most six.** Recording a look equal in
  all six fields to an existing entry deletes that entry first (it moves
  to the top with the new time). After recording, only the six newest
  (`used_until` descending, then id descending) are kept.
- **Ruling 140 — the current look is never offered.** The row lists the
  entries whose six fields differ from the saved appearance. (Restoring
  an earlier look and saving makes the look it replaced an entry; the
  restored one, now current, drops out of the row.)
- **Ruling 141 — restoring never saves.** A button sets the form's six
  fields and refreshes the previews, exactly like a preset (presets do
  not carry dark_mode; earlier looks do). The organiser saves as usual,
  which records the look being replaced: every step can be undone.
- **Ruling 142 — the buttons.** `<button type="button"
  class="appearance-preset" data-accent data-background data-font
  data-corners data-header data-dark_mode>`: the colour dot as in the
  presets, then "{font label} · {header label}" and on a second line
  `<small>` "until {date}" with `date_format(localtime(used_until),
  "j. M, H:i")` for German (the format is a translatable string, "j M,
  H:i" in English) so it reads "bis 16. Dez., 06:12". The accessible
  name is the whole text. The section is `hidden` until the script
  wires it, like the presets.
- **Ruling 143 — a value the form no longer accepts.** A stored value
  that is not among a field's current choices (a font removed in a later
  version) is skipped when the button fills the form: that field keeps
  its current value. The entry is still shown, with the font label
  falling back to the raw key.
- **Ruling 144 — storage.** Model `theming.EarlierLook` (fields as
  `Appearance`'s six, plus `used_until` DateTimeField with an index),
  migration 0006; not registered in the admin; deleted with nothing else
  (no foreign key). No personal data.

## 4. Translations (German)

| English | German |
|---|---|
| Recently used | Zuletzt verwendet |
| until {date} | bis {date} |
| j M, H:i (date format) | j. M, H:i |
| earlier look (verbose name) | früheres Erscheinungsbild |
| earlier looks | frühere Erscheinungsbilder |

## 5. Tests (high level)

- A save that changes the colour records the old look with all six
  fields; a save changing only the club name or welcome text records
  nothing; a code save records nothing.
- Recording a look that exists moves it to the top; a seventh look drops
  the oldest; order newest first.
- The change page shows the row with one button per entry other than the
  current look, with the six data attributes, the label and the date; no
  entries → no section.
- The script: the earlier-look buttons set dark_mode too, skip values a
  select does not offer, and reload the previews (a static check of the
  script text like the presets' tests, plus a browser check by the
  controller).
- A view-only user sees the row too (buttons are harmless without a save
  button) — or not: follow how the presets behave for view-only users.
- German: heading and the date line, RED with the old catalogue.

## 8. Builder check amendments (binding; they win over earlier sections)

1. **Script budget.** appearance-admin.js is 9878 bytes against a 10240
   cap in two tests (test_dark_mode_editor, test_theming). Raise both caps
   to 12288 with a comment naming this round; do not golf the script.
2. **One click handler for both rows.** Generalise the preset handler: for
   every `#appearance-presets button[data-accent]` and every name in
   `looks` (the six), take `button.dataset[name]`; skip it when undefined
   (presets carry no dark_mode, so they still leave dark mode alone); apply
   the accent only when it matches the script's six-digit test; apply a
   select's value only when one of its options has that value (Ruling 143).
   Then `syncPicker()`, `syncNote()`, `reloadPreviews()`. Keep the `names`
   line unchanged; update the tests that pin the old handler text. Buttons
   stay server-rendered (a test counts `createElement("button")`).
3. **Model.** `EarlierLook` in theming/models.py, migration
   `0006_earlierlook`: accent CharField(7), background/font/corners/header
   CharField(10), dark_mode CharField(4), `used_until` DateTimeField; no
   `choices` (stale values must load; no AlterField churn); defaults as
   `Appearance`; `ordering = ["-used_until", "-id"]`, an index on
   `used_until`; `save()` normalises the accent with `normalize_hex`.
4. **Recording.** A helper `theming/history.py::record_earlier_look(old,
   new, now)` taking two dicts of the six values. `save_model` reads the
   stored look fresh, `Appearance.objects.filter(pk=1).values(*LOOK).first()`
   (never the 60 s cache), before `super().save_model()`, and compares with
   the form's values with the accent normalised (`normalize_hex`; a
   ValueError counts as changed). Not `form.changed_data`: "#1F6F5C" vs
   "#1f6f5c" or "#abc" vs "#aabbcc" must record nothing. After recording:
   delete entries equal to the *new* current look too (a restored look
   must not hold a hidden slot), then keep the six newest
   (`values_list("pk")[6:]` then `filter(pk__in=…).delete()`). The admin's
   atomic save is enough; two organisers saving at once may leave a rare
   duplicate, accepted.
5. **Context.** In `render_change_form`, the row comes from the saved
   appearance (`Appearance.load()`), not `obj` (a failed POST carries typed
   values): `context["earlier_looks"]`, a list of dicts with the six
   values, `font_label` and `header_label` from
   `dict(Appearance.Font.choices).get(v, v)` (and Header), and `until`.
6. **Date.** `pgettext("date format", "j M, H:i")` (German "j. M, H:i")
   for a date in the current year, `pgettext("date format", "j M Y, H:i")`
   (German "j. M Y, H:i") otherwise; rendered with
   `date_format(localtime(used_until), fmt)`.
7. **Template.** Inside the existing `<section id="appearance-presets">`,
   after the presets row: `{% if earlier_looks and has_change_permission %}`
   an `<h3>` "Recently used" and a second `.appearance-preset-row`. The
   section's single `hidden` and the script's `presets.hidden = false`
   cover both rows. Button: swatch, a `<span>` with "{font} · {header}" and
   `<small>` "until {date}" on its own line
   (`.appearance-preset small{display:block;color:var(--body-quiet-color)}`).
8. **View-only users** see neither row (the presets already never show for
   them: they have no form fields). Test with the `staff_client` helper.
9. **Tests** follow the existing style: script text assertions, HTML
   string checks with `**EN`. Freeze time by monkeypatching
   `django.utils.timezone.now`; create entries directly for ordering, ties
   (id breaks them) and the cap. Include "#ABC" posted against a stored
   "#aabbcc" (records nothing) and a code save (records nothing). Run
   `makemigrations --check`.

## 9. Final review fixes

Binding; they win over earlier sections (§2, Ruling 142 and §8.5 on the
button text and the context).

- **Ruling 152 — buttons that say what differs.** "{font} · {header}"
  alone renders looks that differ only in dark mode, background or
  corners identically, and for screen-reader users looks that differ
  only in colour too (the swatch is `aria-hidden`). Now:
  - For each of background, corners and dark_mode whose value is not the
    same across the current look and all the looks shown in the row,
    every button adds its value for that field, in that order. Labels
    (pgettext context "earlier look"): "Plain background", "Tinted
    background", "Square corners", "Soft corners", "Round corners"; dark
    mode uses the `DarkMode` choice labels ("Follow the device", "Always
    light"). A value no longer among the choices shows its raw key (as
    the font does, Ruling 143). Example: "Modern · Club colour · Always
    light".
  - A look whose accent (normalised), background, font, corners and
    header equal one of `PRESETS` starts with that preset's label instead
    of "{font} · {header}" ("Forest" instead of "Standard · Light"); the
    field labels above still follow when they apply (dark mode is never
    part of a preset).
  - Every button carries `<span class="visually-hidden">` (the Django
    admin's own class in admin/css/base.css) with "colour %(hex)s"
    (context "earlier look", hex in capitals: "colour #A23B72") between
    the label and the date, so accessible names differ when only the
    colour does. No such text when the swatch is empty (an invalid
    colour).
  - The `<small>` "until …" stays as it is. The context's `font_label`
    and `header_label` give way to `label` (the whole visible text) and
    `colour` (the hidden text, empty without a swatch).
- **Ruling 153 — the row reads the stored look fresh.**
  `Appearance.save()` clears the 60-second cache before the admin's
  transaction commits, so a concurrent read can re-cache the old look,
  and `Appearance.load()` would then hide the look just replaced.
  `render_change_form` passes the look from the same fresh query
  `save_model` uses (`_stored_look()`:
  `Appearance.objects.filter(pk=1).values(*LOOK).first()`), falling back
  to `Appearance.load()` only when there is no row.
- **Ruling 154 — tests that pin the guards.** Mutations that survived the
  suite now fail a test each: in appearance-admin.js the option check
  (`option.value === value`) and the six-digit colour guard
  (`sixDigits.test(value)` before setting the accent), pinned by script
  text like the other script tests; `_clean` in theming/history.py no
  longer normalising the colour (a recorded look posted back with the
  colour in capitals must leave no duplicate); `_until` comparing UTC
  years instead of Zurich years (with "now" frozen at 12:00 on 1 Jan 2027
  in Zurich, an entry at 23:30 UTC on 31 Dec 2026, 00:30 in Zurich, shows
  no year; with "now" at 00:30 on 1 Jan 2027 in Zurich, still 2026 in UTC,
  an entry at 23:00 on 31 Dec 2026 in Zurich shows its year).

German for the new strings is added later by the controller (§4 style);
until then the German page shows them in English.

## 10. Final review fixes (second pass)

- **Ruling 195: every part of an earlier look's label names its field,** in the words of the form:
  "Light header" / "Club-colour header", "Plain/Tinted background", "Square/Soft/Round corners",
  "Dark mode follows the device" / "Always light" (German: "Kopfzeile hell" / "Kopfzeile in
  Vereinsfarbe", "Hintergrund schlicht / leicht getönt", "Ecken eckig / sanft / rund", "Dunkler Modus
  wie Gerät" / "Immer hell"). So "Kopfzeile hell" and "Immer hell" no longer read as the same thing.
  The hidden colour starts with a comma, so a screen reader does not run it into the label, and the
  swatch keeps its shape when a long label wraps on a phone.
