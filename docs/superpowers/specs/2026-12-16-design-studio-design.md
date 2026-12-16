# Round 7 — a design studio for the club's look

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; every open choice is a numbered Ruling below).

## 1. Why

The user asked for design work and "maybe allowing the customer to design his
own theme". The theme editor already has a club colour, background, font,
corners, six ready-made styles, logo colour suggestions, a logo, a cover
picture, and live previews of the session page (light and dark) and the
confirmation email. Three gaps remain:

1. **The header is always white.** Site builders let a club put its colour in
   the header band (see the header-style previews of Duke's theme redesign and
   Shopify's theme editor). A coloured header is the single strongest brand
   signal on a phone: on Android the browser bar already takes the club colour
   (`theme-color`), and a coloured header continues it.
2. **The preview never shows the home page**, the page families see first and
   the only one with the cover picture (Ruling 34 left a link instead). The
   preview also ignores the club name and welcome text until they are saved.
3. **Colours from the cover picture.** Photo-to-theme tools (HueFrame,
   PhotoColors) take the main colours of a photo as candidates and then check
   contrast. The editor already does this for the logo (round 3), in the
   browser; the cover is the larger, more colourful picture.

Research sources: Shopify theme editor docs (live preview through CSS
variables), Stora storefront theme editor (live preview beside the controls),
Oxford site colour theme guidance (preview before publishing), HueFrame and
PhotoColors (photo to palette with contrast checks), Duke theme redesign
(header style previews).

## 2. What families see

- With the **club-colour header**, every member page (home, session, confirm,
  manage, privacy, errors) has a header band in the club colour with the club
  name in white or dark ink, whichever reads better. The logo sits on a small
  light plate so dark logos stay legible. On Android the browser bar and the
  header become one band.
- With the **light header** (the default and today's look) nothing changes.

## 3. What organisers see in the theme editor

- A new field **Header** ("Kopfzeile") in the look fieldset, after Corners:
  a select with "Light" ("Hell") and "Club colour" ("Vereinsfarbe"). Help
  text: "The band at the top of every page." ("Das Band zuoberst auf jeder
  Seite.")
- The ready-made styles also set the header (Ruling 39).
- Above the light and dark previews, a **page switch**: two radio buttons,
  "Home page" ("Startseite") and "Session page" ("Anlass-Seite"), in a
  fieldset with the legend "Show" ("Anzeigen"). Home page is chosen first.
  Without JavaScript the switch is hidden and the previews show the home page.
- The previews follow, without saving: the club colour, background, font,
  corners, header, **club name, welcome text, cover focus, the remove-cover
  tick, and a newly chosen cover file** (shown from the browser; nothing is
  uploaded before Save).
- Under the club colour, after the logo swatches, a second row of swatches
  "From your cover picture:" ("Aus Ihrem Titelbild:") with up to five colours
  of the saved cover, or of a newly chosen cover file. Clicking one sets the
  club colour and reloads the previews, like the logo swatches.

## 4. Rulings

- **Ruling 36.** The header style is a new look choice with two values,
  `light` and `colour`, default `light`, stored on `Appearance.header`
  (`CharField`, `max_length=10`, choices `Appearance.Header`). Existing clubs
  see no change.
- **Ruling 37.** Colours of the club-colour header:
  light mode: background = the light palette's button colour (`accent`), text
  = `on_accent` (both already chosen for at least 4.5:1);
  dark mode: background = the club colour mixed 30 % into the dark page
  background (a deep tinted band, never a bright slab at night), text = the
  dark text colour nudged towards white until it has at least 4.5:1 on that
  band. A test sweeps many club colours (all presets, black, white, pure
  yellow, pure blue, mid grey, and a grid of hues) and checks 4.5:1 in both
  modes, and that the band is distinct from the page background in dark mode
  (at least 1.2:1).
- **Ruling 38.** On a coloured header the 4 px accent top border is dropped
  (the whole band is the colour) and the logo sits on a plate: background
  `var(--card)` in light mode and a light plate (`#ffffff`) in dark mode too,
  padding 4 px, radius `var(--radius)` capped at 8 px. Dark-ink logos are the
  common case; a white plate keeps them legible on any band.
- **Ruling 39.** Presets gain a header: Lake, Berry and Slate use the
  club-colour header; Forest, Sunshine and Coral keep the light header.
  (Sunshine's yellow and Coral's orange make loud bands; Forest stays the
  quiet default.)
- **Ruling 40.** The browser bar follows the header: `theme_color_light` stays
  the light button colour (it already is); `theme_color_dark` becomes the dark
  band colour when the header is coloured (today: the dark card colour).
- **Ruling 41.** Emails keep their own layout; the header style applies to
  member web pages only. The organiser area keeps Django's admin header (it
  already uses the club colour).
- **Ruling 42.** The home preview shows the club's **real** upcoming sessions,
  the first three, exactly as the home page lists them (the home page is
  public to everyone with the link, so nothing private is shown). With none,
  it shows the real empty notice. The query is shared with the home view, not
  copied.
- **Ruling 43.** Live text: the preview takes `club_name` (cut to 100
  characters) and `welcome_text` (cut to 1000) from its parameters when they
  are present, even when empty; absent parameters keep the saved values. The
  templates escape them as usual.
- **Ruling 44.** Live cover: parameter `cover_focus` (one of the focus values)
  moves the saved cover's crop; `cover=none` hides the cover; `cover=new`
  renders the cover band with an empty image (no `src`, no `srcset`) at the
  phone ratio, which the editor's script fills with the chosen file (an object
  URL, revoked when the file changes). A chosen file wins over the remove
  tick (the form refuses both anyway, and the file is what the organiser
  is looking at). The two crop frames of the cover fieldset keep showing the
  saved cover.
- **Ruling 45.** The page switch adds parameter `page=home|session`
  (default `home`) to the light and dark previews; the email preview is
  unchanged. The choice is not saved.
- **Ruling 46.** Cover colours come from the same browser-side extraction as
  the logo colours (one shared function), from the cover's small file (640 px
  wide, already served) or the chosen file. No server-side extraction. The
  palette still guarantees contrast, and the existing "made a little darker"
  message still explains adjustments after saving.
- **Ruling 47.** Without JavaScript the editor still works: the header select
  saves, the previews render the saved look and the home page; swatches and
  the page switch do not appear.

## 5. Design details

### 5.1 Model and theme

- `Appearance.Header` (`TextChoices`): `LIGHT = "light", _("Light")`,
  `COLOUR = "colour", _("Club colour")`. Field
  `header = models.CharField(_("Header"), max_length=10, choices=Header,
  default=Header.LIGHT, help_text=_("The band at the top of every page."))`.
  Migration `theming/migrations/0003_header.py`.
- `theming/palette.py`: `Palette` gains `header` and `on_header`. Light:
  for the light header `header = card`, `on_header = text`; for the colour
  header `header = accent`, `on_header = on_accent`. Dark: light header
  `header = card`, `on_header = text`; colour header as Ruling 37.
  `build_palettes(accent, tinted=False, coloured_header=False)`. Keyword with a
  default, so existing callers are unchanged.
- `theming/theme.py`: `_colours` emits `--header:` and `--on-header:`.
  `Theme` gains `header: str = "light"` (the style). `theme_color_dark`
  returns `self.dark.header` (equal to the card colour for the light header,
  so nothing changes there).
- `LOOK` in `theming/admin.py` becomes `("accent", "background", "font",
  "corners", "header")`; `_CHOICES` gains `"header"`.

### 5.2 Member pages

- `signups/templates/signups/base.html`: the header element gets
  `class="site-header{% if theme.header == 'colour' %} site-header-colour{% endif %}"`.
- `site.css`: `.site-header` background becomes `var(--header)`, `.brand`
  colour `var(--on-header)`. `.site-header-colour` drops the top border
  (`border-top: 0`) and its bottom border (the band edge is the colour);
  `.site-header-colour .brand img` gets the plate (Ruling 38). Focus outline
  of `.brand` on the coloured band uses `var(--on-header)`. Print: the
  header prints as today (white, no band) — `@media print` resets
  `--header` to white and `--on-header` to black.
- The CSS size cap test (`test_css_rules`) may grow by at most 600 bytes.

### 5.3 Preview

- `theming/admin.py`:
  - `preview_appearance(params)` copies the saved cover facts
    (`cover_width`, `cover_height`, `cover_small_width`, `cover_small_height`,
    `cover_focus`) and applies `header`, `club_name`, `welcome_text`,
    `cover_focus` and `cover` per Rulings 43–44. It never loads blobs
    (`Appearance.load()` already defers them).
  - `preview_view` renders `signups/home.html` for `page=home` (default) with
    the shared upcoming-sessions list (first three) and `signups/session_detail.html`
    for `page=session`. Both keep `preview_mode` (inert header, main and
    footer; no language form).
  - The home view's query moves to a function in `signups/views.py` (or a
    small module), e.g. `upcoming_sessions(now)`, returning the same
    `(session, places_left)` list; the preview slices `[:3]` of the queryset
    before the list is built (one query).
  - For `cover=new`, the theme gets a `Cover` with empty URLs, width 1600,
    height 600, small 640×240, and the focus position; the template omits
    `src`/`srcset` when the URL is empty and marks the image
    `data-preview-cover`.
- `render_change_form` adds `"page": "home"` to the light and dark preview
  URLs and the club name and welcome text to all preview URLs except the
  email preview (the email shows the club name: include `club_name` there
  too; the email preview reads it the same way).
- `change_form.html`: the page switch above the preview row, `hidden` until
  the script shows it.
- `appearance-admin.js`: `names` gains `header`; text fields `club_name` and
  `welcome_text` reload the previews on `input` with the existing 300 ms
  debounce; `cover_focus`, `remove_cover` and `cover_upload` reload too; on
  each preview frame's `load`, if a chosen cover file exists, set
  `img[data-preview-cover]`'s `src` to its object URL. URLs stay well under
  common limits (welcome text at most 1000 characters, percent-encoded).

### 5.4 Cover colours

- `logoColours(img)` becomes `mainColours(img)` (same algorithm). The script
  tag gains `data-cover-url` (the saved small cover URL, when there is one) and
  `data-cover-swatches-label`. Two independent swatch rows, each with its own
  token so a slow decode never overwrites a newer choice. The cover row comes
  after the logo row. Each swatch keeps the existing accessible name pattern
  ("Use colour #rrggbb").

### 5.5 German

New strings, Swiss spelling, formal "Sie", no "ß": "Header" → "Kopfzeile",
"Light" → "Hell", "Club colour" → already "Vereinsfarbe" (check the .po;
reuse), "The band at the top of every page." → "Das Band zuoberst auf jeder
Seite.", "Show" → "Anzeigen", "Home page" → "Startseite", "Session page" →
"Anlass-Seite", "From your cover picture:" → "Aus Ihrem Titelbild:".

## 6. Tests (high level)

- Palette: Ruling 37 sweep; light header colours equal card/text.
- Theme CSS contains `--header` and `--on-header` in both modes;
  `theme_color_dark` per Ruling 40.
- Member pages: `site-header-colour` present only for the colour header, on
  home, session, manage, privacy and 404 pages.
- Editor: header field shown and saved; view-only organisers see it read-only;
  presets carry `data-header`.
- Preview: `page=home` lists real sessions (at most three, one query for the
  list), the empty notice with none; `page=session` unchanged; bad `page`
  falls back to home; `club_name`/`welcome_text` live and escaped (a
  `<script>` in the welcome text arrives escaped); `cover_focus` moves the
  crop; `cover=none` hides the cover; `cover=new` renders an empty
  `data-preview-cover` image; blobs never loaded (assert deferred).
- German: the new strings render in German.
- Browser (controller, not unit tests): coloured header in light and dark,
  axe clean, the page switch, the new-cover preview, the cover swatches.

## 7. Out of scope

- More fonts or web fonts; custom CSS; per-page header choices; a header
  picture; dark-mode policy (always light / follow the device); saving the
  preview page choice; server-side colour extraction; the email header.
