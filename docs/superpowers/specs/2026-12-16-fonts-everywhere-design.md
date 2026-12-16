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

## 8. Builder check amendments (binding; they win over earlier sections)

1. **Help text in the form, not the model.** `AppearanceForm.Meta.help_texts`
   gets `"font": _("Standard uses each device's own letters. The others come
   with the site, so every family sees the same letters.")`; no model
   help_text.
2. **Model and migration.** `Appearance.Font` gains `MODERN = "modern",
   _("Modern")` and `LEGIBLE = "legible", _("Easy to read")`;
   `theming/migrations/0005_font_choices.py` alters `font` with all five
   choices (same verbose name, default and `max_length=10`), depending on
   `0004_dark_mode`. Run `makemigrations --check` (no test does).
3. **`FONT_STACKS`** gains `modern` and `legible`; the `rounded` and
   `classic` strings change as in Ruling 99 (so `EMAIL_FONTS`' keys follow).
   `FONT_FACES = {"rounded": ("Nunito", "nunito", "200 1000"), "classic":
   ("Literata", "literata", "200 900"), "modern": ("Figtree", "figtree",
   "300 900"), "legible": ("Atkinson Hyperlegible Next",
   "atkinson-hyperlegible-next", "200 800")}` (family, file stem, weights
   from each package's `wght.css`; Literata's `wght` files, not `opsz`).
   `theme_from` uses `FONT_FACES.get(appearance.font)`, so a bogus value
   gives no faces and no preload.
4. **`Theme`** is a frozen dataclass: append `font_faces: str = ""` and
   `font_preload: str | None = None` after `dark_mode`.
5. **`EMAIL_FONTS`** gets the two new entries —
   modern `'"Segoe UI", system-ui, -apple-system, Roboto, sans-serif'`,
   legible `'Verdana, "Segoe UI", system-ui, -apple-system, Roboto, sans-serif'` —
   and the lookup becomes strict, `EMAIL_FONTS[theme.font_stack]`, so a
   forgotten key fails loudly. tests/test_email_html.py's parametrised font
   test gains `("modern", '"Segoe UI"')` and `("legible", "Verdana")`, plus
   a test that no email part names Nunito, Literata, Figtree or Atkinson.
6. **A consistency test:** `Appearance.Font.values == list(FONT_STACKS)`,
   `set(FONT_FACES) | {"standard"} == set(FONT_STACKS)`, and `EMAIL_FONTS`
   has one entry per stack.
7. **Presets test.** tests/test_appearance_admin.py's preset tuple for Lake
   changes from "standard" to "modern" (spec-mandated).
8. **Poster preload.** poster.html (standalone) also gets
   `{% if theme.font_preload %}<link rel="preload" href="{{ theme.font_preload }}" as="font" type="font/woff2" crossorigin>{% endif %}`
   before its `<style>`, so a printout right away has the font. The
   preload `href` and the `@font-face` URL come from the same `static()`
   call, so they match byte for byte (a mismatch downloads twice).
9. **Caching.** whitenoise revalidates static files every 60 s by default.
   settings.py gets `WHITENOISE_IMMUTABLE_FILE_TEST` that marks files under
   `/theming/fonts/` immutable (a one-year cache), with the comment "Font
   files never change; a new version gets a new file name." A test checks
   the function's answer for a font URL and for site.css.
10. **Format.** `format("woff2")` on purpose (the package CSS says
    `woff2-variations`; every browser with variable fonts accepts `woff2`).
11. **Numbers.** The eight files total about 253 KB (latin: Nunito 39 KB,
    Literata 52 KB, Figtree 20 KB, Atkinson 34 KB). Package version 5.3.1.
    Do not copy italic files. The poster's 900 weight clamps to 800 for
    Atkinson — no change.
12. **No script change**: `_CHOICES["font"]` uses `Appearance.Font.values`,
    the preset buttons pass `data-font` generically, and the JS `names` line
    (pinned by tests) stays.
13. README "Your club's look" line about letters names the five fonts and
    credits the faces under the SIL Open Font Licence 1.1; the privacy text
    stays true.

## 9. After the final review

- **Ruling 124 — plain `format("woff2")` stays.** Browsers that read woff2
  but not variable fonts (iOS 10 Safari, Firefox 52 ESR) draw the file's
  default weight, which is thin for Nunito (200) and Figtree (300).
  `format("woff2-variations")` would send them to the system fonts instead,
  but its support in current browsers could not be checked here beyond
  Chromium, and a wrong guess there would cost every visitor the font.
  Those devices are very rare; the trade-off is accepted.
- The font files are pinned by SHA-256 in the tests: they are cached for
  ten years under fixed names, so a changed file must get a new name.
- WhiteNoise's immutable header is tested through the test client, and the
  editor preview, the poster's preload URL and an unknown stored font in
  emails are covered.
