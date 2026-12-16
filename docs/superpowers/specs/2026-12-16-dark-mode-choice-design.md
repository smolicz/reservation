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

## 8. Builder check amendments (binding; they win over earlier sections)

The builder check (sonnet, read-only) found three blockers and eight points
to fold in. All are settled here.

1. **Presets must not touch the choice (Ruling 81 made concrete).** The
   script's preset loop sets every field in `names` from the button's data
   attributes; a missing attribute would empty the select and break Save.
   Keep the line `const names = ["accent", "background", "font", "corners", "header"];`
   exactly (tests/test_header_style.py pins it) for the presets, and add
   `const looks = [...names, "dark_mode"];` for the fields map, the
   early-return guard, `previewUrl` and the change listeners. The preset
   loop keeps `names`. A test reads the script and checks that the preset
   loop iterates `names`, not `looks`.
2. **The form.** `dark_mode` joins `AppearanceForm.Meta.fields`, after
   `header`. The shared test helper `form_data()` in
   tests/test_appearance_admin.py gains `"dark_mode": "auto"` (one line; it
   feeds about 24 save tests).
3. **German label (Ruling 82 detail).** The msgid "Dark mode" already
   exists ("Dunkler Modus", the preview caption). The field's label reuses
   it: German shows "Dunkler Modus" for both. The choices are "Wie das
   Gerät" and "Immer hell".
4. **The preview clamp** is one line in the preview view, right after `mode`
   is computed: `if not theme.dark_mode: mode = "light"`; it covers
   `css_for_mode`, `preview_mode` and `data-mode` for both pages.
5. **Plumbing.** `LOOK` gains `dark_mode` after `header` (the fieldset order,
   the initial preview URLs and `preview_appearance` follow); `_CHOICES`
   gains `"dark_mode": Appearance.DarkMode.values`. `DarkMode` is nested in
   `Appearance` like `Header`. `theme_from` sets
   `dark_mode = appearance.dark_mode != Appearance.DarkMode.OFF`, so a bad
   stored value follows the device.
6. **No cache change.** `Theme` is rebuilt per call; only the row is cached
   and the cache is cleared on save. The spec's caching aside is void.
7. **base.html, byte-identical for `auto`:**
   `<html lang="…"{% if preview_mode %} data-mode="{{ preview_mode }}"{% elif not theme.dark_mode %} data-mode="light"{% endif %}>`;
   the two `theme-color` metas only `{% if theme.dark_mode %}`, else one
   `<meta name="theme-color" content="{{ theme.theme_color_light }}">`.
8. **CSS (Ruling 80).** Inside the dark media query the dimming rule becomes
   `:root:not([data-mode="light"]) .cover img { filter: brightness(.85); }`;
   after the `:root[data-mode="dark"]` block add
   `:root[data-mode="dark"] .cover img { filter: brightness(.85); }`.
   tests/test_cover_home.py's literal assertion on the old rule changes with
   it (a spec-mandated change). Budgets: site.css 14990, script 10240.
9. **The note, accessibly.** In change_form.html's preview loop, under the
   dark preview's label only (`{% if preview.mode == "dark" %}` — the email
   preview is mode "light"):
   `<div class="appearance-dark-note" aria-live="polite"><p{% if not dark_off %} hidden{% endif %}>…</p></div>`;
   the live region is always present and the script toggles `hidden` on the
   inner `<p>` on the select's `change` event at once.
   `render_change_form` sets `context["dark_off"] = obj.dark_mode == "off"`
   (after a failed save `obj` carries the typed value). View-only organisers
   get the server-rendered note.
10. **Editor tests**: the select comes right after Header; a view-only
    organiser gets no `name="dark_mode"` input; the note's visibility for
    both saved values.
11. **Scope confirmed.** Poster, attendance list, emails, the organiser
    area's colours and the favicon are unaffected; there are no custom error
    pages. tests/test_theming.py's check for `prefers-color-scheme: dark` on
    `/` stays valid for `auto`.

## 9. Controller amendments after the browser check

**Ruling 84 — the note sits above both previews.** In the browser, the note
under the dark preview's label pushed the dark frame about 40 px below the
light one, so the two previews no longer lined up side by side. Pushing the
frames to the bottom of equal-height columns does not work either: on wide
screens the email preview shares the row and is taller, so both page frames
would drop far below their labels. The live region therefore moves out of
the loop to sit once between the **Show** switch and the preview row, with
`margin: 0 0 1rem`. The sentence names dark mode, so it reads on its own; both
frames start at the same height at 1300 and 1920 px. This replaces §8.9's
placement; everything else in §8.9 stands.

## 10. Final review amendments

The whole-round review (with fixes) found one Important issue and six Minor
ones; all are fixed in one commit.

- **Ruling 79 amended — "only light".** A page that declares plain
  `color-scheme: light` is what Chrome's and Samsung Internet's "darken
  websites" features darken by themselves, which would bring back the very
  problem an "Always light" club escapes. For `off` the public pages now
  declare `color-scheme: only light` in the inline theme CSS
  (`css_for_mode("light", only=True)`) and carry
  `<meta name="color-scheme" content="only light">`. Browsers that do not
  know `only` treat it as light. The poster and the previews keep plain
  `light`. Worth checking on an Android phone with page darkening on.
- README: the note sits above the previews; "Always light" covers the
  members' pages, the organiser area keeps its own switch.
- The view-only test asserts the shown note; the page test covers the
  confirm page; every rule of site.css's dark block must start with the
  `:root:not([data-mode="light"])` guard; the script syncs the note with a
  value the browser restored on reload; site.css's header comment and
  `Appearance.DarkMode.OFF` in admin.py.
