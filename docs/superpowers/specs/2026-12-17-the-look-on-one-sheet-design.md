# Round 86: the look on one sheet

Date: 2026-12-17. Rulings 4101–4110; builder check 4121–4139 (§3); main session 4140–4149;
built 4150a… (§4).

## 1. Why

A club's look lives in the Appearance editor, but its flyers, its notice-board posters and its
social-media pictures are made elsewhere: in Canva, Word or a print shop, often by a
helper who has never seen the editor. Today's site builders keep a club's colours, fonts and
logo in one place so that everything made for it matches (Wix's Harmony editor has a «brand»
set-up, HubSpot keeps global theme settings). This app already knows all of it, and its
colours are adjusted so that text on them stays readable. A helper who copies a colour from a
screenshot gets neither.

## 2. Rulings

- **4101 — the sheet.** A page «Your look on one sheet» («Ihr Erscheinungsbild auf einem
  Blatt») in the organisers' area, reached from the Appearance editor (a link next to «See
  the previews») and from the organisers' start page's look card if there is one. It shows
  the saved look (not unsaved changes) and says so.
- **4102 — the colours.** One swatch per colour the pages use: the club colour (as chosen,
  and as the pages draw buttons and links if they differ, with a line saying why: «made
  darker so text on it stays readable»), the second colour if any, the page background and
  the cards, the text colour, and the text colour that goes on each coloured swatch. Each
  swatch names its colour in HEX, RGB and (for print shops) an approximate CMYK, and a
  «Copy» button copies the HEX (works without script: the code is selectable text).
- **4103 — good pairs.** A small grid «Text on colour» shows which combinations read well
  (contrast ≥ 4.5:1) and which do not, with the ratio, so a helper does not put white text
  on the club's yellow.
- **4104 — the fonts.** The text font and the heading font by name, each with a sample line
  in the font itself, where to get it (the font's own site or Google Fonts, as the fonts
  round names them), and the size steps the pages use («Heading», «Text»).
- **4105 — the logo.** The logo as uploaded (download), on light and on the club colour
  (with its plate rule, Ruling 2001), and the club's home-screen icon as PNG (download).
- **4106 — shapes.** The corners (a sample button and card with the radius in px), the card
  style, the header's look (light / club colour / second colour), the pattern and the edge,
  each as a small drawing — the thumbnails of round 69 are the model.
- **4107 — print.** The page prints on one A4 sheet (portrait): no navigation, swatches in
  colour (`print-color-adjust: exact`), the club's name and the date at the top.
- **4108 — dark mode.** The sheet shows the light look; a second short section «On dark
  screens» shows the dark header, page and card colours when the club allows dark mode.
- **4109 — who can see it.** Organisers only (staff, the same permission as the Appearance
  editor). Nothing on it is secret, but it is not a family page.
- **4110 — tests.** The colours on the sheet equal the theme's computed colours (light and
  dark) for several looks; the contrast grid's ratios; the fonts' names; downloads; one A4
  page in print emulation (Chromium); German.

## 3. Builder check (Rulings 4121–4139) and what the main session decided

The read-only builder check binds over §2 where they differ. In short:

- **Where (4121).** A third route in `AppearanceAdmin.get_urls`:
  `/admin/theming/appearance/sheet/` (`admin:theming_appearance_sheet`), the method
  `sheet` beside `phone`, the context in a new pure `theming/look_sheet.py`, the page
  `theming/templates/admin/theming/appearance/sheet.html`. Permission: `admin_view` plus
  `_require_view_or_change` (view or change Appearance), `require_safe`. The link sits in
  the editor's `object-tools` row and opens a new tab (the sheet shows the saved look). The
  start page gets nothing (there is no look card).
- **Which look (4122).** The saved row, read fresh
  (`theme_from(Appearance.objects.defer(*BLOB_FIELDS).get(pk=1))`), never a plan and never
  GET parameters. While a plan runs, one line says so; the icons follow the site («as the
  site shows it today»).
- **Colours (4123).** `Theme.accent_colour` (new field, the chosen colour). Compare roles
  directly (`light.accent`, `light.link`, `dark.accent` against the chosen colour), not
  `Palette.adjusted`. Swatches in the order of 4123 with HEX (upper case) and RGB, and
  the text on a swatch is its own `on_*` colour. Round 84's button colours come from a
  public `Theme.button_colours(palette)`, which `_button_props` itself calls.
- **No CMYK (4124).** One line instead: print shops convert with their own profile.
- **Contrast grid (4125).** Computed in Python with `palette.contrast`; three levels (4.5,
  3, below); ratios truncated to one decimal; words and marks, not colour alone; the pairs
  the site uses marked; a row for the colour as chosen only when it differs from the
  button.
- **Fonts (4126).** `FONT_SOURCES` beside `FONT_FACES`; sizes from `site.css`; Standard has
  its own row; woff2 files are never offered as downloads.
- **Logo and icons (4127).** `download` links (same origin); three tiles; the plate rule
  of round 77 (Rulings 3221–3224, not 2001): unconditional on a coloured header, on a dark
  page only with `logo_dark_plate`. Icons 512 and 180 px.
- **Shapes (4128).** The look's thumbnail once, as an overview; every shape drawn for real
  from the theme's values (card props through one wrapper, radii from `RADII`, pattern and
  edge masks).
- **Print (4129).** A stand-alone page like the poster, `css_for_mode("light")` without
  `text=True`, `@page{size:A4;margin:15mm}`, no `overflow:hidden`; one page is a tested
  property (Chromium PDF page count), not a clip.
- **Copy (4130).** A ~400-byte inline script following `admin-share.js`'s contract; each
  button named with its code and role.
- **Dark (4131).** Titles follow `Theme.mode` (auto, dark off, always dark).
- **German (4132), language (4133), accessibility (4134), caps (4138).** As written below.

Main-session rulings:

- **Ruling 4140 — §3 binds.** Every correction in 4135 is accepted. Draft 4102's CMYK, 4101's
  start-page link and 4105's «Ruling 2001» are struck.
- **Ruling 4141 — where the fonts come from, provably.** The repository already names each
  font's home: the first line of its `*-OFL.txt` gives the project's address
  (`github.com/googlefonts/nunito`, `…/literata`, `erikdkennedy/figtree`,
  `googlefonts/atkinson-hyperlegible-next`). Those project pages carry the installable
  font files, which is what a helper with Word or Canva needs. `FONT_SOURCES[key]` is
  `{"page": <that address>}` only. There is no designer column: the repository does not know
  the designers, and the licence line names «The … Project Authors». A test reads each OFL
  file's first line and requires `FONT_SOURCES[key]["page"]` to be the address in it, so
  the sheet cannot name a page the licence does not. No address is typed from memory, and
  there is no hand check.
- **Ruling 4142 — round 84's button colours.** If round 84 as merged has no public
  `Theme.button_colours`, step 1 of this round adds it (`_button_props` calls it, and every
  theme's CSS stays byte for byte, under the existing hash pins).
- **Ruling 4143 — round 85's header.** The header swatch's caption reads the effective
  `theme.header` («light», «colour», «second»). The logo's header tile follows it.
- **Ruling 4144 — the A4 worst case.** The test's worst case is the one in 4137, plus a
  second colour, a glow and «always dark» (two section titles), in German (the longer
  words). One page in Chromium's print PDF.
- **Ruling 4145 — numbers in German.** Ratios use `floatformat:"1"` after truncation in
  Python (a `Decimal` string), so «4,5» in German and «4.5» in English. A test checks
  both.
- **Ruling 4146 — the README and the test tour.** One line where the poster, programme
  and year are listed, and one step in `docs/test-tour.md` («Print the look on one sheet»).
- **Ruling 4147 — order.** Built after round 85 (which is after round 84). No migration.
- **Ruling 4148 — the German is the main session's.** The implementer writes the English
  msgids with `# Translators:` comments and `tests/test_german_round86.py` marked xfail
  («German written by the main session»). It never runs makemessages or compilemessages.
- **Ruling 4149 — byte guarantees.** `site.css`, `appearance-admin.js`, `look-code.js`,
  `admin-share.js`, `look-mix.js` and `tint.css` are untouched. The sheet's own CSS lives in
  its template (no new static file, no cap needed).

The builder check's full text follows.


Read-only. Worktree `wt/integ` (HEAD de81236, rounds up to 83 and 81, 82). Rounds 84 and 85 are NOT built there; I read their specs (`docs/superpowers/specs/2026-12-17-a-style-for-the-buttons-design.md`, `...-a-header-in-the-second-colour-design.md`, §3 binds) and say where their code must be reached. Line numbers are from this worktree. Scratch: `bc86/calc.py` (palettes for five clubs). Nothing in any worktree was touched; no server was started.

### 4121 - Where the organisers' area lives, the permission, the URL, the link

- The organisers' area is Django's admin at `/admin/` (`config/urls.py:5`). There is no custom organisers' site. The Appearance editor is `AppearanceAdmin` (`theming/admin.py:517` ff.), a singleton: `changelist_view` redirects to its one change page (`:761-765`), add/delete are refused (`:755-759`).
- Standalone organiser pages are routes added in a ModelAdmin's `get_urls`, wrapped in `self.admin_site.admin_view(...)`: `AppearanceAdmin.get_urls` (`theming/admin.py:699-716`: `phone/`, `preview/`, `preview/email/`, prepended before `super().get_urls()` so no `<path:object_id>/` catch-all eats them) and `SessionAdmin.get_urls` (`signups/admin.py:1132-1192`: `year/`, `programme/`, `poster`, ...). Two precedents for the page itself: `phone.html` (extends `admin/base_site.html`, breadcrumb, `each_context`) and `poster.html`/`programme.html` (stand-alone, see 4129).
- **Ruling: a third route in `AppearanceAdmin.get_urls`**: `path("sheet/", self.admin_site.admin_view(self.sheet), name="theming_appearance_sheet")` -> `/admin/theming/appearance/sheet/`, `reverse("admin:theming_appearance_sheet")`. View method `sheet(self, request)` in `theming/admin.py` beside `phone` (`:730`); the heavy lifting (building the context: swatches, grid, fonts, shapes) in a new module `theming/look_sheet.py` (pure functions, no request), so tests can call it without the admin. Template `theming/templates/admin/theming/appearance/sheet.html` (theming comes before `django.contrib.admin` in INSTALLED_APPS, that is why the admin templates live there). Not `signups/admin.py`: the colours are the theming app's.
- **Permission (reuse as is):** `admin_view` (active staff) then `self._require_view_or_change(request)` (`theming/admin.py:718-720`: `has_view_or_change_permission` = `theming.view_appearance` or `theming.change_appearance`, change includes view). The draft's 4109 says «staff, the same permission as the Appearance editor» - correct it to this exact check: a staff user without an Appearance permission gets 403, as at `phone/`. Method: `@require_safe` (GET/HEAD only); `admin_view` already adds `never_cache`.
- **The link.** «See the previews» (`change_form.html:181`) is `<p class="appearance-jump">`, an in-page anchor to `#appearance-previews-heading`, and the rule at `:95` sets `.appearance-jump{display:none}` from 54rem container width. On a wide screen it does not exist, so the draft's «a link next to “See the previews”» would be invisible exactly where organisers work. **Ruling: put the link in Django's `object-tools` row** (`{% block object-tools-items %}{{ block.super }}<li><a href="{% url 'admin:theming_appearance_sheet' %}" target="_blank" rel="noopener">...` in `change_form.html`; the tidy round styles that row, `tests/test_organisers_pages_tidy.py:140`). Opens in a new tab with the usual `(opens in a new tab)` visually-hidden word (as `look_code`, `theming/admin.py:671-673`), because the editor may hold unsaved changes and the sheet shows the saved look (4102). Shown to everyone who sees the editor (view-only users included). One link is enough (no second one beside «See it on a phone», the `look_code` field, `theming/admin.py:652-692`).
- **The organisers' start page has no «look card».** `theming/templates/admin/index.html` shows only `first_steps`, `coming_up` and the app list (`:44-47`); the first-steps steps link to `admin:theming_appearance_changelist` (`signups/templatetags/organiser.py:85,88`). «Glance» (`admin-glance.css`) is the sessions' glance. **Strike «and from the organisers' start page's look card if there is one».** The app list already reaches the editor, and the editor reaches the sheet. No change to `index.html`, `first_steps` or `signups/admin.py`.
- Breadcrumb on the page: Home > Appearance > the sheet (as `phone.html:18-24`), back link `{% url 'admin:theming_appearance_change' pk %}` («Zurück zum Erscheinungsbild», existing msgid «Back to the appearance»).

### 4122 - Which look: saved, fresh, the club's own (not the plan's)

- The editor reads the saved look fresh from the database, not the 60 s cache (`_stored_look`, `theming/admin.py:142-144`; `look_check` is fed `Appearance.objects.defer(*BLOB_FIELDS).get(pk=1)`, `:~560`). **Ruling:** the sheet builds `theme = theme_from(Appearance.objects.defer(*BLOB_FIELDS).get(pk=1))`, so a look saved a second ago is on the sheet. (`own_theme()` = `theme_from(Appearance.load())`, `theme.py:574`, is cached; `current_theme()` `:564` applies a plan.)
- A plan (round 8x «look for a season») changes what families see, the icons and the logo-less favicon; the club's own saved look is what the sheet shows, as `year.py:269` does («the organiser's page: the club's own», Ruling 833). **Missing in the draft:** while a plan runs say so in one line under the title (reuse the helpers of `theming/plans.py:106-121`; do not reuse `running_plan_notice()`'s text as is, its second sentence is about editing): «Until 3 January the site shows the style “Winter”; this sheet shows your own look.» Its German in 4132. The icons are the exception: `app_icon` draws from `current_theme()` (`theming/views.py:84-95`), so during a plan the icon downloads are the plan's. Either hide the icon section while a plan runs, with a one-line reason, or label it; **ruling: label it «as the site shows it today»** and keep the download.
- Unsaved changes: never; the sheet takes no `GET` look parameters (no preview tokens, no `?code=`). Say it in the line under the title (existing wording idea: «It shows the saved look.»).

### 4123 - Colours: where they come from, the swatches, as chosen vs as drawn

Source: `Theme.light` / `Theme.dark` (`theming/theme.py:207`ff.), `Palette` (`theming/palette.py:153-176`), built once by `build_palettes(accent, tinted, coloured_header, second, glow, paper)` (`palette.py:386`, called from `theme_from` `theme.py:476-490`). Palette fields: `bg card text muted border accent on_accent link edge header on_header pattern adjusted second on_second second_edge glow_a glow_b`. Meaning in light (`_light`, `palette.py:257-274`): `accent` = the BUTTON colour (the chosen colour, or nudged darker only when neither white nor ink reaches 4.5:1 on it, `button != accent`), `on_accent` = white or ink, `link` = the chosen colour stepped to 4.5:1 on page and card, `edge` = 3:1 outline of buttons and date tiles, `header`/`on_header` = band (club-colour band only with a colour header; else card white + text), `pattern` = the band's pattern tone. Dark (`_dark`, `:277-292`): `accent` is the same as `link` (stepped towards white), `header` = `dark_band` (round 82). With glow/paper (`_with_glow` `:437-`, `_with_paper`) `link`, `border`, `edge`, `second_edge` (and paper's `text`, `muted`) are stepped again: use `theme.light`/`theme.dark`, never `theme.admin_palettes` (the organisers' own, without glow and grain).

- **The chosen colour is not in `Theme`.** `theme_from` reads `appearance.accent` (falling back to `DEFAULT_ACCENT` if invalid, `theme.py:477-482`) and drops it; `Theme` keeps only `second_colour` (the chosen one, `theme.py:240` area). **Ruling:** add `accent_colour: str = DEFAULT_ACCENT` to `Theme` (set in `theme_from` from the normalised `accent`; one field, one line, the dataclass is frozen with defaults; no test pins the field list - builder greps `Theme(` in tests to be sure). The alternative (re-reading `Appearance.accent` in the view) would duplicate the invalid-value fallback.
- **`Palette.adjusted` cannot be used for the wording.** It is `button != accent or link != accent` in light (`:272`), `link != accent` in dark (`:291`), and glow/paper re-set it with «today's meaning with the glow's link» (`:439ff`, `:495`). Measured (`bc86/calc.py`): yellow `#f2c400` -> button stays `#f2c400` (ink text 11.6:1), only the link goes to `#886e00`, yet `adjusted` is True; `#ffeb3b` same; `#808080` button unchanged (ink 4.88), link `#6e6e6e`; `#000000` light unchanged, dark accent `#8a8a8a`. **Ruling: compare roles directly**, each role's drawn value with the chosen one, per mode:
  - buttons: `light.accent != chosen` -> «made darker so the text on it stays readable»;
  - links: `light.link != chosen` -> «made darker so it stays readable as text on the page»;
  - dark pages: `dark.accent != chosen` (dark accent = dark link) -> «lightened for dark pages» (round 82/3701 keeps the chosen colour on dark pages where it already reads; the header band is `dark.header`, its own swatch).
  Show the «as chosen» swatch only once (first), and for each role a note only when it differs. When nothing differs: «The pages draw this colour as chosen.» The draft's two-values wording («as chosen, and as the pages draw buttons and links if they differ») hides that buttons and links differ separately - yellow is the example, the test case.
- **The list of swatches** (light = «On the pages and on paper»; each swatch: colour block, role name, HEX, RGB, a «Copy» button; the text colour printed on the block is the palette's own `on_*` where one exists, else `text`; HEX/RGB are printed on a white label under the block, never on the block, so they read at any colour):
  1. Club colour, as chosen: `theme.accent_colour`.
  2. Buttons: depends on round 84's style (`theme.buttons`): Filled and Bold -> `light.accent` with `light.on_accent` (Bold also its line `--text`, shadow `light.edge`, `Theme._card_props`-like rule of 84); Tinted -> `--btn-tint` with `--btn-ink`; Outlined -> line `light.edge`, words `--btn-ink`, fill none (card). Draw one real sample button in the style (4128).
  3. Links and words in the club colour: `light.link`.
  4. Outlines (buttons, date tiles): `light.edge`.
  5. Header band: `light.header` with `light.on_header`, caption from the effective header (round 85's `header_of`/`Theme.header`: Light / Club colour / Second colour); with a light header this is the card white - still listed, it is what the band is. If `theme.pattern != "none"`: the pattern tone `light.pattern` as a small stripe on the same swatch, not a swatch of its own.
  6. Second colour (only if `theme.has_second`): chosen = `theme.second_colour`; drawn = `light.second` with `light.on_second` (differs when `_with_second` nudged it, `palette.py:~358-372`); its outline `light.second_edge` only as RGB data inside the swatch's note, not a swatch. Round 85: when the header is «second», swatch 5 is this colour and `light.header` is the band's nudged second (round 85 §3 «Palette 4028»).
  7. Page background: `light.bg` (tinted background -> mixed; glow -> add `light.glow_a`, `light.glow_b` as two small swatches «Glow, left» / «Glow, right» only when `theme.glow`, from `palette.glow_a/b`, they are empty without a glow; paper -> one line «with a fine paper grain», no swatch).
  8. Cards: `light.card`.
  9. Text: `light.text`; 10. Quiet text: `light.muted`; 11. Lines and borders: `light.border`.
  That is 10-13 swatches in light.
  - Dark section (4131) swatches: page `dark.bg`, cards `dark.card`, text `dark.text`, buttons `dark.accent` with `dark.on_accent`, links `dark.link`, header `dark.header` with `dark.on_header`, second `dark.second` with `dark.on_second` (if any).
- **Round 84 reach.** Round 84 §3 puts `--btn-tint`, `--btn-hover`, `--btn-ink` in `Theme._button_props(palette)` as a CSS string, computed by `button_tint` in `theming/palette.py` for Tinted and Outlined only. **Ruling: the build of round 84 (or the first step of round 86) exposes a public `Theme.button_colours(palette) -> (tint, hover, ink) | None`** that `_button_props` itself calls; the sheet must not parse CSS. If round 84 has not been built that way, round 86's plan starts with that three-line refactor (its tests already pin the string). Same for round 85's effective header: read `theme.header` (after 85 it is the effective one, `second` only with a second colour).
- Hex case: the app stores and emits lowercase `#rrggbb`; design tools show uppercase. **Ruling: print uppercase `#1F6F5C`, copy the same text** (with the `#`); the tests compare case-insensitively. RGB as `31, 111, 92`, with `rgb(31 111 92)` not used.

### 4124 - CMYK: dropped

- No colour profile is anywhere in the project (grep: no ICC, no CMYK; `theming/` has only OKLab/OKLCH helpers). A naive `1-r-k` conversion is what I tried in `bc86/calc.py`; it gives numbers such as `#f2c400 -> C0 M19 Y100 K5` and `#1f6f5c -> C72 M0 Y17 K56` that no print shop's profile would produce: bright greens, blues and yellows fall out of CMYK gamut and the naive K is far too heavy; a helper who types them into a layout programme gets a muddier colour than the HEX would. Four more numbers on each of 13 swatches also costs the A4 page (4129).
- **Ruling: no CMYK numbers.** HEX and RGB only. One line in the colours section instead: «Print shops convert these colours with their own profile. Give them the HEX code and ask for a test print.» («Druckereien rechnen diese Farben mit ihrem eigenen Profil um. Geben Sie ihnen den HEX-Code und bitten Sie um einen Probedruck.») Strike «an approximate CMYK» from 4102 and the HEX/RGB/CMYK from the title block of the draft.
- If the club insists later: one pure function `naive_cmyk(hex)` in `theming/look_sheet.py` (K = 1-max(r,g,b), C/M/Y = (1-c-K)/(1-K), rounded to whole percents, pure black C0 M0 Y0 K100) with the word «roughly» printed next to each value - not built now.

### 4125 - The contrast grid: pairs, function, thresholds

- The project's function: `theming.palette.contrast(a, b)` (`palette.py:77-81`, WCAG ratio of two `#rrggbb`), thresholds `TEXT_MIN = 4.5` and `UI_MIN = 3.0` (`:24-25`), white `WHITE` and `INK = "#0b0f10"` (`:21-22`). Use these, no second formula.
- **Ruling: the grid is computed in Python from the palette**, in `look_sheet.py`, never by script. Rows = backgrounds as drawn (light): page `bg`, cards `card`, buttons (the club colour as the pages draw it: `accent`), second colour `second` (if any), header band `header` (if it is not the card white), plus one extra row, «club colour as chosen» (`accent_colour`) **only when it differs from the drawn button colour**, because that is the row that shows why the sheet exists (white on `#f2c400` = 1.66:1, which the draft's own example needs). Columns = text colours a helper can pick: «page text» `text`, «quiet text» `muted`, «club-colour text» `link`, «white» `WHITE`, «dark» `INK`. At most 6 x 5 = 30 cells; skip a cell whose column colour equals the row colour (contrast 1.0).
- Each cell: the ratio, **truncated, not rounded, to one decimal** (4.49 must never print as «4.5» next to a «too weak»), and a word and a mark, not colour alone: ≥ 4.5 «good» with a tick; ≥ 3.0 «large text only» with a tilde; below «too weak» with a cross. A small sample «Aa» in that pair. The pair the site itself uses on that row (`on_accent` on `accent`, `on_header` on `header`, `on_second` on `second`, `text` on `bg`/`card`) is marked with a dot and the legend «used on your pages». Never claim a pair «good» that is only ≥ 3.
- The draft's «contrast ≥ 4.5:1 reads well, else not» is 2 levels in WCAG; keep three because the project uses `UI_MIN = 3` for lines and large text (`palette.py:25`); say so in one line under the grid («Large text is 24 px or 19 px bold and up.»).
- Dark: no second grid on the A4 page; the dark section lists its own ratios only in the «used» pairs (`dark.text` on `dark.bg`, `dark.on_accent` on `dark.accent`, `dark.on_header` on `dark.header`) as a single line each. Tests (4137) check every printed ratio against `contrast`.

### 4126 - Fonts: what the code knows, what it does not

- Defined in `theming/theme.py`: `FONT_STACKS` (`:19-26`: standard, rounded, classic, modern, legible), `FONT_FACES` (`:29-34`: key -> (family, file stem, weight range): `rounded` Nunito 200-1000, `classic` Literata 200-900, `modern` Figtree 300-900, `legible` Atkinson Hyperlegible Next 200-800; `standard` is not in it), `FONT_SUBSETS` (latin, latin-ext). Labels: `Appearance.Font` / `HeadingFont` (`theming/models.py:92-107`): Standard, Rounded, Classic, Modern, «Easy to read» (German «Standard, Abgerundet, Klassisch, Modern, Gut lesbar», `locale/de`). `theme_from` resolves the heading font (`:~500-515`, «same» -> the text font; `Theme.font`, `Theme.heading_font` resolved, never «same»). Files and licences: `theming/static/theming/fonts/*.woff2` (variable, latin and latin-ext subsets) and one `*-OFL.txt` per family (SIL Open Font Licence 1.1; header comment `theme.py:28-29`: «@fontsource-variable 5.3.1»). Served by WhiteNoise (`config/settings.py:74`).
- **What it does NOT know: any home page, designer or download address.** The fonts round (`docs/superpowers/specs/2026-12-16-fonts-everywhere-design.md:24`) says the opposite of the draft: «Google Fonts or any font service is out»; it names only the @fontsource npm packages. The draft's «where to get it (the font's own site or Google Fonts, as the fonts round names them)» is wrong: the round names none. The woff2 files are web subsets: usable by a browser, not installable in Word or Canva, so they must not be offered as «download the font».
- **Ruling:** a new table `FONT_SOURCES` in `theming/look_sheet.py` (not in `theme.py`: that file is hot and cap-constrained by tests), keyed by the same keys as `FONT_FACES`, with `designer`, `page` (the font's public page), `licence` («SIL Open Font Licence 1.1», the same words in every language) and the licence file `static("theming/fonts/<stem>-OFL.txt")`. A test asserts `FONT_SOURCES.keys() == FONT_FACES.keys()` and that `FONT_FACES[k][1]` matches the licence file's stem and that the file exists, so adding a fifth font fails until it is listed. The addresses are not knowable from the repository (no network was used here): **the builder must fill and hand-check them** (expected: the Google Fonts specimen pages `https://fonts.google.com/specimen/Nunito`, `/Literata`, `/Figtree`, `/Atkinson+Hyperlegible+Next`, which carry the same open-licence families and the download button; Atkinson also has its maker's page, the Braille Institute's). Printed as text as well as a link, so the printed sheet carries the address. The first hand check is a build step, never a test (no network in tests).
- Standard: «each device's own font (San Francisco, Segoe UI, Roboto). Nothing to download. For print, a similar plain sans such as Arial.» One row, no link.
- Per font row (text and headings; if the heading font equals the text font, one row «Text and headings»): the family name, its key label («Rounded»), a sample line in the font itself drawn with the theme's own `--font`/`--heading-font` custom properties (the sheet's `<style>` includes `theme.font_faces`, as `css_for_mode` already writes it, `theme.py:389-404`), designer, licence name + file link, the page link.
- **«The size steps the pages use»** - real values from `signups/static/signups/site.css`: `h1` `clamp(1.6rem, 5vw, 2.1rem)` weight 750 (`:58`), `h2` `1.25rem` weight 700 (`:59`), text `1rem` (`:104`), the headings use `--heading-font` (`:60`), session titles 1.125rem 700 (`:308`); «Larger text» (`Theme.text_size`, `LARGER_TEXT = html{font-size:112.5%}`, `theme.py:65`) scales all by 1.125. **Ruling:** print the steps in px at the usual 16 px root: «Heading 34 px (26 px on phones), subheading 20 px, text 16 px», plus «18 px text with “Larger text”» when `theme.text_size == "larger"` (all ×1.125). Computed from named constants in `look_sheet.py` with a test that greps `site.css` for `clamp(1.6rem, 5vw, 2.1rem)` so a change in the CSS fails the test rather than the sheet lying. Weights 700/750: also tell the helper «bold» (one line).

### 4127 - Logo and icons

- Logo: `Theme.logo_url` = `/brand/logo?v=<version>` or None (`theme.py:~493`); the view `brand_logo` (`theming/views.py:70-75`) serves the stored bytes with `Content-Type` of the upload (`Appearance.logo_type`: only PNG, JPEG or WebP, `theming/logo.py:sniff_image_type`; there is no SVG), `Cache-Control` by the version, no `Content-Disposition`; public, same origin. Max 300 KB (`MAX_LOGO_BYTES`). **Ruling: a plain `<a href="{{ theme.logo_url }}" download="<slug>-logo.<ext>">`** (the `download` attribute works for same-origin URLs; no new view). Name: `slugify(club_name)` or `club` + `-logo` + extension from `logo_type` (`png`/`jpg`/`webp`); the extension map and the slug are in `look_sheet.py`, tested. Say the format and pixel size: `logo_height` is stored (`models.py:347`), the width/height of the file are not on `Theme` - read both with `theming.logo.logo_size(bytes)` from the fresh row (the row is read without BLOB_FIELDS; read `logo` alone with `values_list` as `_saved_logo` does, `views.py:57-66`) and print «400 x 200 px, PNG, 31 KB». Without a logo (`logo_url is None`): the logo section says «No logo uploaded yet.» with a link to the editor's logo field (`...change#id_logo`), icons below show the club's first letter (`theming/views.py:41-51`). No tiles.
- The tiles (three, each the logo at 40 px high beside the page colour as the pages draw it):
  1. «On the page»: the logo bare on `light.bg`/`light.card`.
  2. «On the club colour» = what the pages draw on the header band: **always on the white plate** `background:#fff; padding:4px; border-radius:min(var(--radius),8px)` (`signups/static/signups/site.css:88`, `.site-header-colour .brand img`). The poster does the same with a card-coloured plate (`poster.html:56`, `.logo{padding:2mm 3mm;background:var(--card)}`). Tile background: the header colour (`light.header`) when the effective header is colour or second (round 85: «the coloured header's plate is unconditional», 4032), else the club colour as the buttons draw it (`light.accent`) - state which in the caption. The draft's «(with its plate rule, Ruling 2001)» cites a ruling that is not the plate's: the plate is Rulings **3221-3224** (round 77, `models.py:343`, `theme.py:90-93 PLATE_CSS`), site.css:88 for the coloured header, README for the user-facing words. Strike «Ruling 2001».
  3. «On a dark page» (only when dark mode is not «off», 4131): the logo on `dark.bg`; **with the plate only if `theme.logo_plate`** (= `logo_url and appearance.logo_dark_plate`, `theme.py:231`, `:~552`; decided when saved, `forms.py:484`), else bare; `PLATE_CSS` itself is `@media screen` and `.brand img,.welcome>img` only (`theme.py:93`), so the sheet writes its own 3-property plate rule for the tile, not that CSS.
  The tile CSS must be `print-color-adjust: exact`.
- Icons: views `app_icon` (`theming/views.py:84-103`), URLs `reverse("app_icon", kwargs={"name": "icon-512"})` -> `/icons/icon-512.png` (also `icon-192`, `maskable-512`; Apple: `reverse("apple_touch_icon")` `/apple-touch-icon.png` 180 px) with `?v=<icons_version(theme)>` (`theming/icons.py:40-45`). `ICONS` (`icons.py:22-27`) has sizes and kinds («rounded», «maskable» safe zone, «full» for Apple). **Ruling: offer two downloads, `icon-512.png` («Home-screen icon, 512 px») and `apple-touch-icon.png` («iPhone, 180 px»)**, `download="<slug>-icon-512.png"`; show the 512 at 64 px and the apple at 60 px (as `home_screen_icons`, `theming/admin.py:616-650`, already draws the saved ones; reuse its markup idea, not the function: it is a readonly-field formatter on `obj`). Maskable stays out (a helper has no use for it). Use `icons_version(theme)` of the sheet's own theme (the fresh own look) in `?v=` - but see 4122: the file served is the current (planned) look's.
- The two sentences about icons in print: A4 gets the icon at 20 mm; downloads are links, printed as plain text of their file names, no URLs.

### 4128 - Shapes: can round 69's thumbnails be reused?

- `theming/thumbs.py:look_thumb(values)` (`:29-75`) + `look-thumb.css` (3652 bytes) + `_look_thumb.html`: one fixed 64 x 44 px picture of the WHOLE look (page, light band, one card with «Aa», the button bar, the second dot), classes from tables (`RADII` 2/4/8 px, `CARDS`, `EDGES`, `FONTS`). It is built from a look dict and `build_palettes`; it has no pattern (nothing in `look_thumb` reads `pattern`), no button style (round 84 §3 adds `thumb-tinted/-outlined/-bold-button` only to the editor's chooser), the header only light/colour (`thumbs.py:37`; round 85 §2 4007 adds the second header to the thumb), and every shape appears only in combination, at 64 px. So it cannot show «corners», «card style», «header», «pattern», «edge» one by one at a size a helper can read on A4.
- **Ruling: reuse the thumbnail once, as the look's small overview picture** (`{% include "admin/theming/appearance/_look_thumb.html" with thumb=... %}` scaled 2.5x with `zoom`/`transform`, next to the club name at the top; link `look-thumb.css` on the sheet; `look_thumb(_look_of(appearance))` with the fresh row), **and draw each shape for real in the sheet's own CSS, from the theme's real values:**
  - Corners: a real card and a real button with `border-radius: theme.radius` / `theme.button_radius` (`theme.py:109-113` `RADII`: square 4/4, soft 10/10, round 18/999) and the word + px («Soft: cards 10 px, buttons 10 px»; the round buttons «fully round»). Label from `Appearance.Corners`.
  - Card style: a sample card with the real `--card-line` and `--card-shadow` (`Theme._card_props(light)`, `theme.py:308-322`: soft = none, outline = 1px line at 30 %, bold = 2px line + 4px solid shadow in `edge`). **`_card_props` is private**: the builder either calls `theme._card_props(theme.light)` from `theming/look_sheet.py` (same package, acceptable; nothing outside `theme.py` calls a `Theme._…` today, so call it through one wrapper) or makes it public; do NOT add the card CSS to the sheet by hand (it would drift).
  - Buttons: round 84's style, one sample, built from `Theme.button_colours` (4123) and `_card_props`'s sibling; rule text only when style is not Filled.
  - Header + pattern + edge: one real strip, a `div` with `background: var(--header); color: var(--on-header)`, the pattern as the site draws it (the masks `theming/static/theming/patterns/{dots,waves,confetti}.svg` in `--pattern`, `site.css:~339-360`) and the edge masks `theming/static/theming/edges/{curve,slant,wave}.svg` (`edge.css`: the rule is `@media screen`, so the sheet needs its own copy of the ~8 lines **without** the `@media screen`, and with `-webkit-mask`/`mask` as there; or link `edge.css` only when the edge is not straight (`base.html:25`) and add a `@media print` override - builder's choice, measure). Mask files are static assets: paths via `static()`. A test checks that the names the sheet uses equal `Appearance.Pattern.values`/`Appearance.Edge.values` minus «none»/«straight».
  - Names for these: the existing choice labels (`Appearance.Corners/CardStyle/Header/Pattern/Edge` TextChoices, `models.py:141-190`) so the German is already translated.
- If a «shape» is not set (pattern none, edge straight, card soft), print its name only («No pattern») - no empty drawing.
- Forced-colours and print: the shape drawings are `print-color-adjust: exact`; the masks print in Chromium (tested) and in Firefox; Safari's print drops masks: acceptable, the band prints straight, say nothing.

### 4129 - Print: one A4 portrait page

- The precedents: `poster.html:135-160` and `programme.html:150-175`: `@page { size: A4; margin: 15mm }`, `@media print` hides `.toolbar`, `.sheet` becomes `height: 266mm; overflow: hidden; background none; box-shadow none`, and (`@media screen and (min-width: 53rem)`) the screen shows the page «exactly as it prints» with `height: 296mm; padding: 15mm; overflow: hidden`; `print-color-adjust: exact` at `poster.html:54`, `programme.html:57`; the print button is `<button type="button" data-print hidden>` shown by an inline script that also wires `window.print()` (`poster.html:~180-187`, `year.html:89`); the body `<style>{{ theme_css }}</style>` is `theme.css_for_mode("light")` with no `text=True` (`poster.py:56`, `programme.py:125`). `year.html:60-79` is the admin-template variant: `@page { size: A4; margin: 15mm; }` and hiding `#header, .breadcrumbs, #nav-sidebar, ...`.
- **Ruling: stand-alone page like the poster** (own `<!doctype html>`, not `admin/base_site.html`): the sheet must print without Django's header, sidebar and dark-mode toggle and must show the club's fonts in sample lines (`font_faces` in `theme_css`). Toolbar (screen only, hidden in print): «Back to the appearance» link, «Print» button, the plan note. Because it is not an admin template there is no breadcrumb: the toolbar's back link replaces it (this replaces the breadcrumb sentence at the end of 4121). `<meta name="robots" content="noindex">` as the poster; `lang` as the active language.
- Use `theme.css_for_mode("light")` with `text=False` as the poster and programme do: `text=True` also writes `LARGER_TEXT` (the page's root becomes 112.5 %, which would grow the A4 sheet by 12.5 % and overflow it), the glow's and paper's `html body` backgrounds and the cards' props (`theme.py:389-404`). The sheet adds its own card/button custom properties (4128).
- **The A4 fit is the risk the draft does not look at.** 15 mm margins -> 180 x 267 mm. The content listed: title block, 10-13 swatches, a contrast grid up to 6 x 5, 2 font rows, 3 logo tiles + 2 icons, 5 shape drawings, a dark section of 7 swatches, notes. A rough budget of the 267 mm: title and intro 22 mm, light swatches (4 across, 3 rows of 22 mm) 72 mm, dark chips (14 mm) 20 mm, grid (8 mm a row, 6 rows) 55 mm, fonts 25 mm, logo and icons 30 mm, shapes 25 mm = about 250 mm: tight, and a long club name or a wrapped note tips it over. **Ruling:** (a) cap the grid at 5 rows (the «quiet text» column and an «as chosen» row equal to the drawn one go), (b) dark swatches as small 4-across chips, (c) 9 pt for notes, (d) `overflow: hidden` as the poster uses it is NOT acceptable here: it would silently cut the dark section. Use `break-inside: avoid` on each section, `@media print { .sheet { height: auto } }`, and a test that fails when the printed document is more than one page (4137). The draft's «prints on one A4 sheet» is then a property the tests hold, not a clip; the builder trims (chip sizes, 8.5 pt) until the worst case in 4137 fits.
- Swatches must print in colour (the browser's default drops backgrounds): `-webkit-print-color-adjust: exact; print-color-adjust: exact` on `.swatch`, tiles, shapes and the grid's sample cells (as `poster.html:54`). The copy buttons, the toolbar and the live region are `display:none` in print; the downloads' addresses are not printed.
- At the top: the club's name (`theme.club_name`), the page title and the date, `{% now "DATE_FORMAT" %}`-style via `django.utils.formats.date_format(timezone.localdate(), "DATE_FORMAT")` (German «17. Dezember 2026»). Not `{% now %}` with a literal format; the club's time zone is the project's (`timezone.localdate`).
- Forced colours: `@media (forced-colors: active)` a one-line rule giving each swatch a 1px `CanvasText` outline (otherwise a swatch vanishes); the HEX/RGB text under it is the only information then, which is why the numbers are text, not images.

### 4130 - Copy buttons: reuse or write

- Existing copy code: (1) `theming/static/theming/look-code.js:53-62` - bound to `input.look-code` in the editor form, adds its own «Copy» button, status word `data-copied`, fallback select; not reusable (needs the form and `LOOK` fields). (2) `signups/static/signups/admin-share.js:54-67` - generic enough: `[data-copy]` buttons (hidden until `navigator.clipboard` exists) copy `document.getElementById(button.dataset.copy).value`; one `.share-status` live region (`:10-15`: empty it first and set the words 50 ms later, so a second copy is announced again), words from `data-done`/`data-failed`; used only on the session change form (`signups/templates/admin/signups/session/change_form.html:6`). It copies `field.value`, so it needs an `<input>` per swatch; 13 selectable inputs would print as boxes. (3) `signups/static/signups/share.js:19-37` (members' pages).
- **Ruling: write the ~400-byte copy script inline in `sheet.html`, in the style of the poster's inline print script, following admin-share.js's contract** (buttons `hidden` and shown only when `navigator.clipboard` exists; `data-copy="<id of the <code>>"`; text from `textContent`; words from `data-done` and `data-failed`; one `<p role="status" class="vh">` live region emptied first; on refusal select the `<code>`'s text with a `Range` and say `data-failed`). Do not edit `admin-share.js` (round 87+ tests pin it: `tests/test_share_picture.py:791`, `test_round2_fixes.py:38`). The HEX stays selectable text in a `<code>` without script, as the draft says (4102), and a keyboard user can tab to each button (44 px high, as the project's buttons).
- German words are existing msgids: `_("Copy")` «Kopieren», `_("Copied")` «Kopiert» (both in `theming/admin.py:~677-678` and `locale/de`), «Select the text and copy it» («Markieren Sie den Text und kopieren Sie ihn») from the same place. Each button's accessible name must include the role: `aria-label="{% blocktranslate %}Copy {{ hex }} ({{ role }}){% endblocktranslate %}"` or `aria-describedby` the role: 13 identical «Kopieren» buttons are a screen-reader trap (the draft misses this).

### 4131 - Dark mode, always-dark and always-light clubs (draft 4108)

- `Theme.mode` (`theme.py:218`): `auto`, `light` (Dark mode «off»), `dark` (always dark) (`MODES`, `:55-56`). Paper, emails, the poster and the programme use the light palette whatever the mode (`css_for_mode("light")`), which is why the sheet's main section is the light look. But for `mode == "dark"` the families never see the light pages: the section's title becomes «On paper and in emails» instead of «On the pages», and the dark section is titled «On the pages». For `mode == "light"` (dark mode off) there is no dark section at all (and no dark logo tile); for `auto` the dark section reads «On dark screens». The draft's «when the club allows dark mode» covers only the last case.
- The dark section lists the colours of 4123 and nothing else (no grid, no shapes, no fonts). The editor's own dark notice words («Dark mode is off: devices in dark mode get the light page too.», `change_form.html:~193`) can be reused for the off case in German.

### 4132 - Existing German to reuse, and the new texts (formal Sie, Swiss «ss», no «ß»)

Existing msgids with their German (`locale/de/LC_MESSAGES/django.po`): Appearance «Erscheinungsbild»; Club colour «Vereinsfarbe»; Second colour (optional) «Zweite Farbe (optional)» (round 85 §4035: «Zweite Farbe», not «Zweitfarbe»); Colours «Farben»; Background «Hintergrund»; Cards «Karten»; Header «Kopfzeile»; Font «Schrift»; Font for headings «Schrift für Überschriften»; Corners «Ecken»; Pattern «Muster»; Edge of the header «Rand der Kopfzeile»; Logo «Logo»; Light/Dark mode «Heller/Dunkler Modus»; Print «Drucken»; Copy/Copied «Kopieren»/«Kopiert»; Preview «Vorschau»; Easy to read «Gut lesbar»; Soft «Sanft», Square «Eckig», Round «Rund», Outlined «Umrandet», Bold «Kräftig»; Back to the appearance «Zurück zum Erscheinungsbild»; Text size «Schriftgrösse»; «Download picture (PNG)» «Bild herunterladen (PNG)»; round 84: «Schaltflächen», «Gefüllt», «Getönt»; round 85: «Zweite Farbe», «Kopfzeile in zweiter Farbe».

Proposals (EN -> DE), each with a `# Translators:` comment:
- Title: «Your look on one sheet» -> «Ihr Erscheinungsbild auf einem Blatt»; browser title the same + club name.
- Object-tools link: «Look on one sheet» -> «Auf einem Blatt» is too short; **«Erscheinungsbild auf einem Blatt»**.
- Intro (screen and print): «The saved look of %(club)s as of %(date)s. For flyers, posters and pictures made elsewhere.» -> «Das gespeicherte Erscheinungsbild von %(club)s, Stand %(date)s. Für Flyer, Plakate und Bilder, die anderswo entstehen.»
- «Changes you have not saved are not on this sheet.» -> «Änderungen, die Sie noch nicht gespeichert haben, stehen nicht auf diesem Blatt.»
- Plan: «Until %(date)s the site shows the style “%(name)s”. This sheet shows your own look.» -> «Bis %(date)s zeigt die Website den Stil «%(name)s». Dieses Blatt zeigt Ihr eigenes Erscheinungsbild.» (quotes as the project writes them in German, check `locale` for «…» vs „…“; the existing plan sentence uses “…” in English msgid and the translator's choice in de).
- Sections: «Colours» «Farben»; «On the pages and on paper» «Auf den Seiten und auf Papier»; «On dark screens» «Auf dunklen Bildschirmen»; «Text on colour» «Text auf Farbe»; «Fonts» «Schriften»; «Logo and icon» «Logo und Symbol»; «Shapes» «Formen».
- Roles: «Club colour as chosen» «Vereinsfarbe, wie gewählt»; «Buttons» «Schaltflächen»; «Links and words in the club colour» «Links und Wörter in der Vereinsfarbe»; «Outlines» «Umrandungen»; «Header» «Kopfzeile»; «Second colour» «Zweite Farbe»; «Page background» «Seitenhintergrund»; «Text» «Text»; «Quiet text» «Zurückhaltender Text»; «Lines and borders» «Linien und Rahmen»; «Glow, left/right» «Leuchten links/rechts».
- Why a colour differs: «Made darker so the text on it stays readable.» «Dunkler gemacht, damit der Text darauf gut lesbar bleibt.»; «Made darker so it stays readable as text on the page.» «Dunkler gemacht, damit es als Text auf der Seite gut lesbar bleibt.»; «Made lighter for dark pages.» «Für dunkle Seiten aufgehellt.»; «The pages draw this colour as chosen.» «Die Seiten zeigen diese Farbe, wie sie gewählt wurde.»
- Print shops: see 4124.
- Grid: «Contrast of text on colour, from 1 to 21. 4.5 and more reads well.» «Kontrast von Text auf Farbe, von 1 bis 21. Ab 4,5 gut lesbar.» (German decimal comma: ratios printed with `localize`/`floatformat`, not `{{ x }}` which follows USE_L10N - test it); marks «good» «gut», «large text only» «nur für grosse Schrift», «too weak» «zu schwach»; «used on your pages» «auf Ihren Seiten verwendet»; «Large text is 24 px or 19 px bold and up.» «Grosse Schrift ist ab 24 px oder 19 px fett.»; column heads «White» «Weiss», «Dark» «Dunkel».
- Fonts: «Text» «Text», «Headings» «Überschriften», «Text and headings» «Text und Überschriften», «Designer» «Gestaltung», «Licence: SIL Open Font Licence 1.1» «Lizenz: SIL Open Font License 1.1» (Swiss/German spelling «Lizenz»; the project's README uses British «Licence» in English only), «Where to get it» «Bezugsquelle», «The device's own font. Nothing to install.» «Die Schrift des jeweiligen Geräts. Nichts zu installieren.», sizes «Heading» «Überschrift», «Subheading» «Zwischenüberschrift», «Text» «Text», «with “Larger text” 18 px» «mit «Grössere Schrift» 18 px» (check the existing de msgid for the Text size choice «Larger» before writing it).
- Logo: «Download the logo (%(format)s, %(size)s)» «Logo herunterladen (%(format)s, %(size)s)»; «On the page» «Auf der Seite»; «On the club colour» «Auf der Vereinsfarbe»; «On a dark page» «Auf einer dunklen Seite»; «The logo sits on a white plate here, as on the pages.» «Das Logo liegt hier auf einer weissen Platte, wie auf den Seiten.»; «No logo uploaded yet.» «Noch kein Logo hochgeladen.»; «Home-screen icon, 512 px» «Symbol für den Startbildschirm, 512 px»; «iPhone, 180 px» «iPhone, 180 px»; «As the site shows it today.» «So zeigt es die Website heute.»
- Shapes: «Corners» «Ecken», «Cards» «Karten», «Buttons» «Schaltflächen», «Header» «Kopfzeile», «Pattern» «Muster», «Edge» «Rand»; «Soft: cards %(card)s, buttons %(button)s» «Sanft: Karten %(card)s, Schaltflächen %(button)s»; «fully round» «ganz rund»; «No pattern» «Kein Muster»; «Straight edge» «Gerader Rand».
- Copy: aria «Copy %(code)s (%(role)s)» «%(code)s kopieren (%(role)s)».
- All `msgid`s via `gettext_lazy`/`{% translate %}` with `# Translators:` lines, then `makemessages -l de` + hand translation + `compilemessages`; the repo's German tests (grep `tests/test_*german*`/`locale`) catch a missed msgid; add the new strings to them.

### 4133 - Page language and the copy of the colour words in other tools

- Active language (the organiser's), not the installation language as the poster uses (`toolbar_lang`): the poster is for the public, the sheet for the organiser and a helper they hand it to. If the helper is not a German reader, they get the HEX and RGB, which are language-free: keep every figure out of sentences so a translated word never carries one.

### 4134 - Accessibility of the sheet itself

- Landmarks and one `<h1>` («Ihr Erscheinungsbild auf einem Blatt»); `<h2>` per section; the swatches a `<ul>`/`<dl>` (role name `dt`, HEX/RGB `dd`), the grid a real `<table>` with `<th scope>`, a `<caption>`. The meaning of «good / too weak» in text and a mark, not colour (4125). `lang` on the page; the font sample lines get `lang` of their text.
- Focus ring: the project's `:focus-visible` rule (poster.html:34) on buttons and links. 44 px targets for Copy (`min-height: 44px`, as `poster.html:44`).

### 4135 - What is wrong, risky or missing in the draft (summary)

1. 4101: the link beside «See the previews» is hidden on wide screens (`change_form.html:95`): use the object-tools row. The start page has no look card: strike. The draft does not say where the page lives: `AppearanceAdmin.get_urls`, `/admin/theming/appearance/sheet/`, `look_sheet.py`.
2. 4102: «as chosen vs as drawn if they differ» - three differing roles, `Palette.adjusted` is the wrong flag (4123); `Theme` does not keep the chosen colour (add `accent_colour`); round 84's tint/ink colours are only in a CSS string (expose `Theme.button_colours`); round 85's header may be the second colour (read `theme.header`). CMYK: dropped (4124).
3. 4103: contrast has three levels; truncate ratios; pair marks not colour alone; the «as chosen» row is the one that matters.
4. 4104: fonts - the code knows no addresses and the fonts round forbids Google Fonts; woff2 subsets are not installable fonts; `FONT_SOURCES` to be written and hand-checked; sizes from `site.css`; mention Standard.
5. 4105: «Ruling 2001» is the wrong number (3221-3224); on the club colour the plate is unconditional (site.css:88), on dark pages only with `logo_dark_plate`; the logo can be absent; types are PNG/JPEG/WebP; the icon downloads are the PLAN's while a plan runs.
6. 4106: thumbnails cannot show single shapes and miss the pattern, buttons and the second header (4128).
7. 4107: one A4 page is a budgeted property, not free: grid size and swatch count must be capped; stand-alone page; `css_for_mode("light")` without `text=True`; test with print emulation and a PDF page count.
8. 4108: ignores `mode == "dark"` and `mode == "light"` (4131).
9. 4109: exact permission is `theming.view_appearance` or `change_appearance` (4121).
10. Missing: the plan (4122), the glow/paper backgrounds on the sheet (4123 item 7), the 13 identical Copy buttons for screen readers (4130), German decimal comma in ratios, forced colours, no-logo state, the `download` filename, language.
11. «Brand kits in today's site builders (Wix's Harmony brand kit, HubSpot's Brand Kit)» in §1: unverified claims about outside products; the other round specs name outside products the same way, so this is the house style, but the builder or the main session should either check them or drop the names (nothing in the code depends on them).

### 4136 - Order of work for the plan

1. `Theme.accent_colour`; `Theme.button_colours(palette)` (if round 84 did not make it); nothing else in `theme.py`.
2. `theming/look_sheet.py`: `sheet_context(theme, appearance_row, today) -> dict` (swatches, grid, fonts, logo, shapes, dark section, plan note), `FONT_SOURCES`, `naive` none.
3. `AppearanceAdmin.sheet` + URL + object-tools link; `sheet.html`.
4. `.po` German, compile.
5. Tests (4137).
6. README: the organiser's section lists the sheet (the README already lists poster, programme, year, as `tests/test_poster.py:390` pins their lines; add the sheet's line the same way).

### 4137 - Tests to add (`tests/test_look_on_one_sheet.py`)

Follow `tests/test_poster.py` (urls, 403, anonymous redirect), `tests/test_year.py:99-120` (staff helper, view/change enough) and `tests/test_organisers_pages_tidy.py` (`needs_chromium`, `site`, `in_chromium`).
- URL/permission: anonymous -> redirect to the admin login; staff without any Appearance permission -> 403; `view_appearance` alone -> 200; `change_appearance` -> 200; POST -> 405; `reverse("admin:theming_appearance_sheet") == "/admin/theming/appearance/sheet/"`; the link is in the editor's `object-tools` for both a viewer and an editor, with `target="_blank"`.
- Colours = theme: for 6+ looks (default green; yellow `#f2c400` with colour header; `#ffeb3b` tinted; black with colour header; grey `#808080`; a second colour `#1d3557`; glow; paper; each of rounds 84's four button styles and round 85's second header once built) parse the page's `<code>` HEX values and equal `theme_from(row).light/dark` fields case-insensitively; RGB triples equal `int(hex[i:i+2],16)`; the yellow sheet says the link is made darker and the button is not (button note absent); the green sheet has no «made darker» note; the dark section absent for `dark_mode == off`, titled «On the pages» for always-dark.
- A look saved a moment ago is on the sheet (fresh read), an unsaved GET parameter `?accent=` is ignored, a running plan shows the plan note and still shows the club's own colours.
- Contrast grid: every printed ratio equals `math.floor(contrast(a, b) * 10) / 10` for the pair; a pair at 4.49 is «too weak»/«large only», not «good»; `on_accent` on `accent` is marked «used»; the «as chosen» row appears only if it differs; white on `#f2c400` shows 1.6 and «too weak»; German page prints «4,5» with comma.
- Fonts: names equal `FONT_FACES` families; `FONT_SOURCES.keys() == FONT_FACES.keys()`; each OFL file exists in `theming/static/theming/fonts/` and matches the stem; Standard has no link; text = heading collapses to one row; sizes match `site.css` (grep for the clamp and 1.25rem).
- Downloads: the logo link has `download=` with the slug and the extension of `logo_type`; no logo -> no tiles, text, link to the field; the icon links resolve with `Client.get` to 200 `image/png`; during a plan the icon section carries its label.
- Logo tiles: header colour -> white-plate class; dark tile plate only when `logo_dark_plate`.
- Shapes: the card's `--card-line`/`--card-shadow` text equals `theme._card_props(theme.light)`; radius px equal `RADII`; pattern/edge file names are in `Appearance.Pattern/Edge.values`; none/straight shows names without drawings.
- Print (Chromium, `needs_chromium`): add a local helper because `VISIT` has no print emulation (`tests/test_organisers_pages_tidy.py:45-84`): `page.emulateMedia({media:"print"})` then `page.pdf({format:"A4", printBackground:false})` and count the pages (`/Type /Page` objects), assert 1 for 3 looks (minimum: green no second; yellow + second + glow + dark; worst case: a 60-character club name, a logo, round buttons, a pattern, a wave edge, all of 4123's swatches); `getComputedStyle(swatch)['print-color-adjust'] == 'exact'`; toolbar `display:none`; also on screen at 1280 px no horizontal overflow; copy buttons hidden without clipboard (`navigator.clipboard` undefined) and shown with it; click writes the HEX (stub `navigator.clipboard.writeText`, as `tests/test_previews_follow_the_form.py:342-353`).
- Source scans: `site.css` has the plate rule at the line the sheet repeats (`.site-header-colour .brand img`), a test pins the repeated 3 properties so the sheet cannot drift; the sheet's CSS has `@page { size: A4; margin: 15mm }` and `print-color-adjust: exact`; no `<script src=...>` and no external URL except the font pages in `FONT_SOURCES`.
- German: msgids exist and none of the new `msgstr` contains «ß» (the project has such a scan, README line 16; reuse it) and the sheet in `de` has «Ihr Erscheinungsbild auf einem Blatt».

### 4138 - Caps and byte-for-byte guarantees to state in the spec

- `theming/theme.py`: only the `accent_colour` field (+1 line in `theme_from`) and, if needed, `button_colours`. Every other theme's CSS stays byte for byte (the existing tests pin `Theme.css` strings).
- `appearance-admin.js` has a byte cap that round 84 uses up (17544 of 17550): the sheet adds no byte to it. `look-code.js` untouched. `admin-share.js` untouched.
- `change_form.html`: one `object-tools-items` block; the editor's `data-*` look machinery, `LOOK`, forms, look codes, saved styles, plans: untouched (the sheet stores nothing; no migration).

### 4139 - Port and server

No dev server was started; nothing was run on 8734 or 8262. The only scripts run were `bc86/calc.py` (pure Python on `theming.palette`).

## 4. What the builder decided (Rulings 4150a–4150t)

Built on ab3c469 with the coordinator's merge repair f0801e8 cherry-picked first, test-first, one
commit per plan task. Measured in Chromium on the dev server (a migrated copy of the check
database, a 400 × 200 px PNG logo with its dark plate), at a device pixel ratio of 2. «Height» is
the sheet's printed content at A4's 180 mm width; the page holds 267 mm:

| Look | Language | Height | A4 pages | Sideways at 1280 / 390 | axe |
|---|---|---|---|---|---|
| default green, follow the device | en | 203.9 mm | 1 | none / none | 0 |
| yellow `#f2c400`, club-colour header, second `#1d3557`, glow, dots, tinted | en | 225.6 mm | 1 | none / none | 0 |
| `#1f4e8c` always dark, outlined, bold cards, round, Nunito | en | 207.3 mm | 1 | none / none | 0 |
| 4144's worst case (below) | en | 240.4 mm | 1 | none / none | 0 |
| 4144's worst case | de (the spec's German) | 260.0 mm | 1 | none / none | 0 |

The worst case: a 60-character club name, a logo, `#cc5500` (drawn darker as button, link and
outline), second `#777777` (drawn darker), the glow, always dark, a header in the second colour
with waves and the wave edge, round corners, outlined buttons, bold cards, Atkinson Hyperlegible
Next with Literata headings, larger text, and a planned style running. The German was checked
with a scratch catalogue outside `locale/` (never staged) holding the spec's German and the
builder's where the spec gives none (all in `tests/test_german_round86.py`); with it the 69 German
tests pass, the A4 one included.

- **4150a – The base.** Round 84's fix met round 85's rename in `theming/thumbs.py` (a NameError
  `coloured`, four failing tests in test_button_style.py) and round 79's sticky button hid bold's
  shadow at 1280 px; the builder's own identical repair was dropped for the coordinator's f0801e8.
- **4150b – The row.** `Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]`, as
  `Appearance.load` does without its cache: a site whose look was never saved gets the sheet of
  the default look, not a 404. The logo's bytes are read alone, fresh, for its size and weight.
- **4150c – The chosen colour.** `Theme.accent_colour` is `normalize_hex(accent)`: lower case, six
  digits; a row written outside `save()` with an unreadable colour shows the default, as the
  palettes take it. Shown in capitals (`#1F6F5C`), as design tools write codes.
- **4150d – Notes by role.** «Made darker so the text on it stays readable.» on the buttons only
  where they draw the club colour (filled and bold) and on the header in the club colour; tinted
  and outlined buttons draw a tint or a line, so no note. The second colour and its header say
  darker or lighter (a new msgid, «Made lighter so the text on it stays readable.»: a dark
  second colour can be lightened). «The pages draw this colour as chosen.» only when the light
  buttons and links and, with dark pages, the dark ones all equal it.
- **4150e – The buttons' swatch by style.** Filled and bold: the club colour as drawn with its
  text colour. Tinted: the tint with its words («Text on it»). Outlined: the outline colour drawn
  as a line on the card colour, with its words; the code is the line's.
- **4150f – Extra codes.** «Text on it» (header, second colour, tinted and outlined buttons),
  «Outline» (the second colour's edge) and «Pattern» (when the header draws one; a stripe on the
  block shows it).
- **4150g – The glows** are two small swatches inside «Page background», each with its code,
  channels and Copy: a row less on A4.
- **4150h – The grid.** Rows: the page, the cards, the club colour, the second colour, and «Club
  colour as chosen» only when drawn otherwise; no header row (the band is always the cards', the
  club colour or the second colour). Columns: page text, club-colour text, white, dark (the
  palette's ink); quiet text is not a column. A colour on itself is «–». The dot marks the text
  colour the pages put on that background.
- **4150i – The grid on paper.** Each cell prints its ratio and mark; the words («good» …) stay on
  screen and for screen readers, and the key under the table names the marks in words. This, the
  icons' names beside them and the look's picture at 1.5× on paper (2× on screen, not 2.5×) put
  the German worst case on one page.
- **4150j – The dark section** sits beside the grid as one row per colour (chip, role, code,
  channels; on screen Copy on a second line), with the three pairs' ratios under it. Titles per
  mode as 4131: «On the pages and on paper» / «On dark screens»; always dark: «On paper and in
  emails» / «On the pages»; always light: no section, and the editor's own line «Dark mode is off:
  devices in dark mode get the light page too.» (already German).
- **4150k – Copy.** Outlined in the link colour, 44 px high, so twenty buttons do not outshout the
  colours. The status is a visible line at the bottom of the window (`role="status"`, emptied
  first), not `class="vh"` as 4130 says: a sighted helper who clicks Copy should see it worked,
  as admin-share.js's status is visible.
- **4150l – Fonts.** One row «Text and headings» when they are the same, else «Text» and
  «Headings»; each with a sample («Games afternoon for young and old», a new msgid, plus the
  digits for the text font), «Where to get it:» with the OFL's address and the licence file on
  one line. Standard: «The device's own font. Nothing to install. For print, a similar plain font
  such as Arial.» The samples are in the page's language, so no `lang` of their own.
- **4150m – Sizes** on one line («Heading: 34 px, bold (26 px on phones) · Subheading: 20 px,
  bold · Text: 16 px»); with larger text a note in the editor's words: «With the text size
  “Larger”: heading 38 px, subheading 23 px, text 18 px.»
- **4150n – Logo tiles.** «On the page», then the band: the second colour with that header, else
  the club colour (as the header draws it, or as the buttons do with a light header), always on
  the white plate; «On a dark page» only with dark pages, on the plate only with
  `logo_dark_plate`. Download «Download the logo (PNG, 400 × 200 px, 1 KB)», named
  `<club-slug>-logo.png|jpg|webp`; no logo: «No logo uploaded yet. → Logo», to the editor's field.
- **4150o – Icons.** 512 px and Apple's 180 px, downloaded as `<club-slug>-icon-512.png` and
  `-icon-180.png`; while a plan runs «As the site shows it today.» under them.
- **4150p – Shapes.** Corners drawn as a card holding a «Sign up» button; the cards drawn with
  their real line and shadow, soft cards by name only; the button in its style with round 84's
  colours; the header as a strip with its pattern (site.css's tile sizes, pinned) and its edge
  (edge.css's masks without `@media screen`, so they print). A straight edge is «Straight edge».
- **4150q – The editor's link** is in the tools row after «History», for viewers too, with the
  «(opens in a new tab)» words already German.
- **4150r – The overview picture** links look-thumb.css; round 69's test that no other template
  names it now names the sheet too (tests/test_look_thumb.py, Ruling 4128).
- **4150s – No byte cap moved.** site.css, signup-bar.css, appearance-admin.js, look-code.js,
  admin-share.js, look-mix.js and tint.css untouched; the sheet's CSS and script live in its
  template. Every theme's CSS is byte for byte (the hash pins hold).
- **4150t – Not done.** No CMYK (4124); no designer names (4141); the German is the main
  session's (4148): the builder's proposals for strings the spec does not give are «Heller
  gemacht, damit der Text darauf gut lesbar bleibt.», «Text darauf», «Umrandung», «Mit feiner
  Papierstruktur.», «Seitentext», «Text in Vereinsfarbe», «Auf Papier und in E-Mails», «Auf den
  Seiten», «Spielnachmittag für Jung und Alt», «Für den Druck eine ähnlich schlichte Schrift wie
  Arial.», «%(size)s px, fett (%(phone)s px auf Handys)», «Mit der Schriftgrösse «Grösser»: …»,
  «Auf der zweiten Farbe», «Text und Überschriften» and «Überschriften».

## 5. Code review (Rulings 4151a–4151i)

The review of round 86 (d7ceb10) compared the sheet with Chromium's computed styles on the home
and session pages for eleven looks: every colour code on the sheet equals what the pages draw.
Permissions, methods, escaping, downloads and print (five German worst cases on one A4 page,
258–259 mm of 267) held; axe found nothing. The main session rules:

- **4151a — the text is 17 px (High).** site.css sets the body to `1.0625rem`; the sheet said
  16 px (18 px with Larger). `TEXT_REM = 1.0625`: 17 px, 19 px with Larger. The test reads the
  body rule itself (`^body \{[^}]*font: 1\.0625rem/`), without the `or` that matched the notice
  band. For a club that chose Larger, the Larger sizes are the main line and the standard sizes
  the note.
- **4151b — the dark logo where the pages put it.** The dark tile shows the logo on the band as
  dark pages draw it (`dark.header`), with the white plate exactly when the pages give it one in
  dark mode (a coloured header, or the logo plate setting). The test pins the cases the pages
  decide, read from the same function the pages use.
- **4151c — «Copied» is announced.** The status line stays rendered (as admin-share's does);
  an empty line is hidden visually, never with `display:none`.
- **4151d — each Copy under its code.** The page background's own Copy comes before the glows'.
- **4151e — the «used on your pages» mark** covers the links in the club colour as well as the
  text.
- **4151f — the button's text colour** gets its own code («Text on it») for filled and bold
  buttons, as the other styles have.
- **4151g — the drawings as the pages draw them.** Bold's sample shadow is 3px as buttons.css;
  the Corners sample uses the club's own button and card styles; «The logo sits on a white
  plate here, as on the pages.» shows only where the pages show the plate.
- **4151h — dark Copy buttons say so.** Their accessible names name the dark section, e.g.
  «Copy #121719 (Page background, dark screens)»; a new msgid if needed, its German given in
  tests/test_german_round86.py.
- **4151i — German (done by the main session).** «Bis zum %(date)s zeigt die Website die
  Vorlage «%(name)s». …» as the catalogue says elsewhere, and «Dunkler gemacht, damit sie als
  Text …» (die Farbe).

### What the fixes decided (Rulings 4151j–4151t)

Built on 324c902, one commit per ruling, each test failing first. Measured in Chromium on the
dev server (a migrated copy of the check database, port 8754).

- **4151j – The plate in one place.** `Theme.logo_on_plate(mode)` is made of the two pieces the
  pages draw with: `Theme.coloured_header`, which base.html now asks for `site-header-colour`
  (site.css's plate on the coloured band), and `Theme._plate_in(mode)`, which `css` and
  `css_for_mode` now write (PLATE_CSS, dark only). The sheet's band tile asks `coloured_header`,
  its dark tile `logo_on_plate("dark")` on `dark.header`. Every page and every theme's CSS is
  byte for byte. In Chromium, for the light, club-colour and second-colour headers, with and
  without the logo's own plate, following the device and always dark (twelve cases), the dark
  home page's band and its logo's plate equal the tile. The tile keeps «On a dark page».
- **4151k – Larger.** Its sizes lead: «Heading: 38 px, bold (29 px on phones) · Subheading:
  23 px, bold · Text: 19 px», then a new note «With the text size “Standard”: heading 34 px,
  subheading 20 px, text 17 px.» The «Larger» note's msgid is no longer used. Chromium computes
  17 and 19.125 px for the text, 33.6 and 37.8 px for the heading (25.6 and 28.8 px at 390 px),
  20 and 22.5 px for the subheading; the sheet rounds half up as before.
- **4151l – The status line.** Empty, `.said:empty { padding: 0; clip-path: inset(50%) }`: a box
  of nothing, still a `role="status"` in the accessibility tree (Chromium finds it by its role
  before anything is said). Print still leaves it out.
- **4151m – Under its code** means right after the code and its RGB line, before «Text on it»,
  the notes and the glows; each glow's Copy already followed its own code. Copy is not printed,
  so the A4 page is unchanged.
- **4151n – «Used».** The page and the cards rows mark the page text and the club-colour text
  (site.css's `a { color: var(--link) }`); the club colour and second colour rows keep their one
  pair, «as chosen» none.
- **4151o – «Text on it»** for filled and bold is `on_accent`, in the light swatch and the dark
  chip, so every style names its words' colour.
- **4151p – The drawings.** The sample buttons' declarations are buttons.css's for each style
  (its `outline-offset` left out: the sample takes no focus); the sample cards wear site.css's
  `.card` line and shadow with its light `--line` and `--shadow` set on `.shape`, the card
  style's own over them. A test reads both files. So the Corners card is the club's card, soft
  included, holding the club's button; the Cards sample stays a name for soft cards (4150p).
- **4151q – The plate's note** shows when the band tile's plate is the pages' (a coloured
  header) or, with dark pages, when the dark tile's is. With a light header it shows only with
  the logo's own plate and dark pages. The «On the club colour» tile keeps its plate (4127).
- **4151r – Dark Copy names.** «Copy %(code)s (%(role)s, dark screens)» for every dark colour,
  following the device or always dark alike (always dark: every screen shows them), built by
  `Swatch.copy_name` beside the existing «Copy %(code)s (%(role)s)», whose German stands. The
  proposal «%(code)s kopieren (%(role)s, dunkle Bildschirme)» is in tests/test_german_round86.py,
  that test alone xfail.
- **4151s – One A4 page.** Measured with Chromium's print PDF and a scratch catalogue outside
  `locale/` (the repository's German and the two new strings): 4144's German worst case 259.2 mm
  of 267; the review's German variants with filled or bold buttons following the device and a
  100-character name 262.4 mm (the dark buttons' «Text darauf» line), tinted 258.4 mm; English
  239–252.6 mm. All one page; nothing trimmed.
- **4151t – Nothing pinned moved.** site.css, signup-bar.css, buttons.css and every script
  untouched, no cap raised; base.html renders as before. axe finds nothing on the sheet.
