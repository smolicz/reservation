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
