# Round 12: fonts that look the same on every device — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

The **Font** choice in Website → Appearance names fonts the device must
already have:

- **Rounded** is `ui-rounded, "SF Pro Rounded", system-ui, …`. Only Apple
  devices have a rounded system font. On Android phones and Windows
  computers — about half the families — "Rounded" shows the same letters as
  "Standard", and the club never finds out.
- **Classic** is `ui-serif, Georgia, Cambria, "Times New Roman", serif`:
  Georgia on Apple and Windows, Noto Serif on Android. The club sees one face
  and the families another.
- There are only three choices, while the rest of the design studio (colour,
  header, cover, corners, dark mode) is rich. Clubs with older members or
  members who read German as a second language have no choice made for easy
  reading.

The privacy page promises "these pages load nothing from other servers", so
Google Fonts or any font service is out.

## 2. What the organiser sees

**Font** offers five choices; the preview shows each at once:

| Value | Label | Face |
|---|---|---|
| standard | Standard | the device's own (unchanged, fastest) |
| rounded | Rounded | Nunito |
| classic | Classic | Literata |
| modern | Modern | Figtree |
| legible | Easy to read | Atkinson Hyperlegible Next |

The help text under the field: "Standard uses each device's own letters.
The others come with the site, so every family sees the same letters."

The **Lake** ready-made style switches to Modern, so the new choice shows up
in the presets; the other five styles keep their fonts.

## 3. Rulings

- **Ruling 95 — fonts come with the site.** The four named faces are
  self-hosted woff2 files under `theming/static/theming/fonts/`, from the
  @fontsource-variable npm packages (version 5.3.x, SIL Open Font Licence
  1.1): for each family the `latin-wght-normal` and `latin-ext-wght-normal`
  files, each with its package's unicode-range, `font-display: swap` and the
  package's weight range. No italic files: the pages use no italic. Each
  family's licence goes next to its files as `<family>-OFL.txt`.
- **Ruling 96 — two new choices.** `Font` gains `modern` and `legible`
  (migration). Labels "Modern" and "Easy to read".
- **Ruling 97 — the font CSS travels with the theme.** `Theme` gains
  `font_faces: str` (the `@font-face` rules of the chosen family only; empty
  for standard) and `font_preload: str | None` (the latin file's URL). The
  `@font-face` rules are appended at the END of `Theme.css` and of
  `css_for_mode(...)` (tests check that both start with `:root{color-scheme`),
  so the public pages, the previews and the poster all get them. URLs come
  from `django.templatetags.static.static()`.
- **Ruling 98 — preload.** base.html adds, when `theme.font_preload`,
  `<link rel="preload" href="…" as="font" type="font/woff2" crossorigin>`
  before the inline `<style>`. Only the latin file (German, French and
  English text); latin-ext loads only when a name needs it.
- **Ruling 99 — family names and fallbacks.** The CSS family names are the
  plain names ("Nunito", "Literata", "Figtree", "Atkinson Hyperlegible
  Next"); each stack puts the family first and keeps today's fallbacks
  after it, so a blocked or slow file still shows sensible letters:
  - rounded: `"Nunito", ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`
  - classic: `"Literata", ui-serif, Georgia, Cambria, "Times New Roman", serif`
  - modern: `"Figtree", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`
  - legible: `"Atkinson Hyperlegible Next", Verdana, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`
- **Ruling 100 — emails keep system fonts.** Mail apps block or ignore web
  fonts, and an email must not fetch anything from the site. `EMAIL_FONTS`
  gains entries for all five stacks; the two new ones use the standard
  email stack (`"Segoe UI", system-ui, -apple-system, Roboto, sans-serif`),
  and legible names Verdana first (`Verdana, "Segoe UI", system-ui, …`),
  which every Windows and Apple system has and which shares Atkinson's open,
  wide letters. Rounded and classic keep their email stacks.
- **Ruling 101 — the organiser area is unchanged.** Django's admin keeps its
  own font; only the preview frames show the club's font.
- **Ruling 102 — README and privacy.** README's "Your club's look" lists the
  five fonts and credits the faces and the licence. The privacy page's
  promise stays true (the files come from the club's own server); no text
  change there.

## 4. Design details

- File names: `theming/static/theming/fonts/nunito-latin-wght-normal.woff2`,
  `nunito-latin-ext-wght-normal.woff2`, and the same pattern for
  `literata`, `figtree`, `atkinson-hyperlegible-next`; licences
  `nunito-OFL.txt` etc. Copy them byte for byte from the npm packages
  (`npm pack @fontsource-variable/<name>@5.3` in a scratch folder; the files
  are in `package/files/`, the licence is `package/LICENSE`). Total about
  290 KB in the repository; a family visit downloads 20–52 KB once.
- `FONT_STACKS` keeps its three keys and adds two; a single table
  `FONT_FACES = {"rounded": ("Nunito", "nunito", "200 1000"), …}` in
  theming/theme.py drives the `@font-face` text (take each weight range from
  the package's `wght.css`).
- The `@font-face` text per file:
  `@font-face{font-family:"Nunito";font-style:normal;font-display:swap;font-weight:200 1000;src:url(/static/theming/fonts/nunito-latin-wght-normal.woff2) format("woff2");unicode-range:…}`
  (`format("woff2")`, which every browser with variable fonts accepts.)
- Presets: `Lake` gets `"font": "modern"`.
- The theme editor's preset buttons and the preview already pass `font`
  through; no script change is expected (check `_CHOICES` in
  theming/admin.py takes the model's choices).
- Fonts are static files: whitenoise serves them with the right type;
  `collectstatic` (Dockerfile) picks them up.

## 5. Tests (high level)

- Each new choice saves, and the page's inline CSS has the family first in
  `--font`, the two `@font-face` rules with the right URLs, `swap`, the
  weight range and the two unicode-ranges, and a preload link to the latin
  file; standard has no `@font-face` and no preload.
- `css` and `css_for_mode` still start with `:root{color-scheme`; the poster
  carries the face rules.
- Every file the CSS names exists under `theming/static/theming/fonts/`, is
  a woff2 (starts with `wOF2`) under 60 KB, and has its licence file.
- Emails use system stacks for all five choices (no family name of a
  self-hosted face in any email part).
- The Lake preset is modern; the form offers five choices; a bogus stored
  value falls back to standard.
- German labels and help text (controller).
