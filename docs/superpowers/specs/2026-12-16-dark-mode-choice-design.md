# Dark mode choice — design (round 10)

Status: approved by the controller (no questions to the user, per their
instruction; every open point is settled by a numbered Ruling).

## 1. Problem

The public pages follow the device: a phone in dark mode gets a dark page
built from the club colour. That suits most clubs, but not all:

- A logo drawn in dark ink on a transparent background nearly disappears on
  the dark header and the dark welcome card (noted by the round 7 review;
  Ruling 38's white plate covers only the coloured band).
- Some clubs want their pages to look the same on every phone, as on their
  printed poster.
- A bright, playful cover picture looks dimmed on a dark page (dark mode
  dims it to 85 % on purpose).

Design tools offer this choice: Shopify themes and site builders let the
owner pick light, dark or automatic colour schemes. Here the club chooses
between two.

## 2. What the organiser sees

In the theme editor, after **Header**, a new select:

> **Dark mode** — Follow the device ▾ / Always light
> *Phones and computers set to dark mode get a dark version of the pages.
> Choose "Always light" if your logo or cover picture does not suit a dark
> page.*

The two previews stay. With "Always light" the dark-mode preview shows what
a phone in dark mode then gets — the light page — and a short note under it
says so: "Dark mode is off: devices in dark mode get the light page too."

## 3. Rulings

- **Ruling 78 — two choices.** `Appearance.dark_mode`: `auto` ("Follow the
  device", the default, today's behaviour) or `off` ("Always light"). No
  "Always dark": the dark palette is derived for reading at night, not as a
  brand look, and no club has asked (YAGNI).
- **Ruling 79 — "Always light" is the light page everywhere.** On every
  public page (home, session, sent, confirm result, manage, privacy):
  `<html data-mode="light">`, the light theme CSS only
  (`css_for_mode("light")`, `color-scheme: light`, so form controls and
  scroll bars are light too), and one `theme-color` meta with the light
  accent and no `media`. Nothing of the dark palette reaches the page.
- **Ruling 80 — the dimmed cover.** The cover's dimming in dark mode applies
  only where the page is actually dark. Today the rule sits unscoped inside
  `@media (prefers-color-scheme: dark)`, so it also dims the light preview
  on an organiser's dark-mode computer; it moves to
  `:root:not([data-mode="light"]) .cover img` inside the media query, plus
  `:root[data-mode="dark"] .cover img` (so the dark preview shows it on a
  light-mode computer too).
- **Ruling 81 — what stays the same.** Emails (always light already),
  posters (light), the organiser area (Django's own light/dark/auto toggle;
  the club colours follow it as today), the calendar feed, presets (a preset
  sets colours, font, corners and header, never the dark-mode choice; the
  club decides that once).
- **Ruling 82 — the preview.** The preview endpoint takes `dark_mode`
  (`auto`/`off`; anything else keeps the saved value) like the other look
  fields. With `off`, `mode=dark` renders the light page (what such a device
  gets). The editor's script sends the select's value and shows or hides the
  note under the dark preview (`hidden` attribute, `aria-live="polite"` on
  the note so a screen reader hears it change). Without JavaScript the
  server renders the note for the saved value.
- **Ruling 83 — the favicon and logo plate** are unchanged.

## 4. Design details

- `theming/models.py`: `class DarkMode(TextChoices): AUTO = "auto",
  _("Follow the device"); OFF = "off", _("Always light")`; field
  `dark_mode = CharField(_("Dark mode"), max_length=4, choices=…,
  default=AUTO, help_text=…)`; migration `theming/0004_dark_mode`.
- `theming/theme.py`: `Theme.dark_mode: bool = True` (follow the device);
  `theme_from` sets it; the cache key/serialisation (check how `Theme` is
  cached) carries it.
- `theming/context.py`: `theme_css` = `theme.css` when `theme.dark_mode`,
  else `theme.css_for_mode("light")`.
- `signups/templates/signups/base.html`: `data-mode` is `preview_mode` in a
  preview, else `"light"` when `not theme.dark_mode`; the two `theme-color`
  metas become one without `media` when `not theme.dark_mode`.
- `theming/admin.py`: `LOOK` gains `dark_mode`, `_CHOICES` too; the preview
  contexts render light when the (preview) appearance has `off`
  (`mode = "light"` passed to `css_for_mode` and as `preview_mode`); the
  change form renders the note under the dark preview, `hidden` unless the
  saved value is `off`.
- `theming/static/theming/appearance-admin.js`: `names` gains `dark_mode`
  (it then rides along in `previewUrl` and the change listeners); toggles
  the note's `hidden`. Budget: the script stays under 10240 bytes.
- `signups/static/signups/site.css`: Ruling 80; budget 14990 bytes.
- Presets (`theming/presets.py`): unchanged (Ruling 81) — check that the
  preset buttons in the script do not reset `dark_mode`.
- README "Your club's look": one bullet.
- German: "Dunkelmodus", "Wie das Gerät", "Immer hell", the help text and
  the note.

## 5. Tests (high level)

- Model default `auto`; migration; form/admin save of `off`.
- Public pages with `off`: `data-mode="light"` on `<html>`, theme CSS
  without `prefers-color-scheme` and with `color-scheme:light`, one
  `theme-color` meta without `media`; with `auto` unchanged byte for byte
  (home page HTML identical to before apart from nothing).
- Every public page template extends base.html, so one parametrised test
  over home, session, privacy, manage and the sent page.
- Preview: `dark_mode=off&mode=dark` renders light (`data-mode="light"`,
  light accent); `dark_mode=bogus` keeps the saved value.
- Editor: the select after Header with its help text; the note under the
  dark preview, hidden for `auto`, shown for `off`; the script lists
  `dark_mode` among the look fields and stays under budget.
- CSS: the dimming rule is scoped (no unscoped `.cover img` filter inside the
  dark media query).
- Presets leave `dark_mode` alone.
- German strings.
