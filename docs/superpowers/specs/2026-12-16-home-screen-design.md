# Round 15: on the home screen — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Families come back to the club's page for every new session, mostly on a
phone. Many keep such a page on the home screen ("Zum Home-Bildschirm" on
iPhone, "Zum Startbildschirm hinzufügen" / "App installieren" on Android).
What they get today does not look like the club:

1. **iPhone shows a screenshot.** The site declares no `apple-touch-icon`.
   Without one, iOS makes the icon from a screenshot of the page: a tiny,
   unreadable picture of the header.
2. **Android shows a generic tile.** There is no web app manifest, so
   Chrome uses the SVG favicon (or a letter it draws itself) and labels the
   icon with the page title.
3. **The club's colours, font and logo stop at the browser.** The site, the
   emails, the poster and (round 14) the share picture carry the club's
   look; the icon a family taps every week does not.

Research:
- iOS ignores manifest icons and takes the `apple-touch-icon` link; without
  one it uses a screenshot. 180 × 180 px is still the size to serve (60 pt
  at 3×), and transparent parts turn black, so the icon must be opaque
  ([realfavicongenerator, 2026](https://realfavicongenerator.net/blog/apple-touch-icon-is-180x180-pixels-but-is-that-still-true),
  [web.dev](https://web.dev/apple-touch-icon)).
- Android wants manifest icons of 192 and 512 px, and a separate
  `maskable` icon with an opaque background that fills the whole square;
  launchers cut it to a circle, a squircle or a rounded square, so the
  content must sit in the central safe zone, a circle of 80 % of the size
  ([MDN](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/How_to/Define_app_icons),
  [web.dev](https://web.dev/articles/maskable-icon)). Android's own model
  is narrower (about 61 %), so content well inside the 80 % circle is the
  safe choice.
- Round 14 (share picture) renders the club's self-hosted fonts with Pillow,
  including the weight axis; the same code draws the letter here.

## 2. What members and organisers see

- **Members:** adding the page to the home screen gives an icon in the
  club's look and the club's name under it:
  - with a logo: the logo on a white tile;
  - without a logo: the first letter of the club name, bold, in the club's
    font, on the club colour (the same letter as the browser tab icon).
- **Organisers:** the appearance page shows a new read-only row **On the
  home screen** with the iPhone icon (rounded square) and the Android icon
  (circle) as they look on a phone, captioned "iPhone" and "Android".

Nothing changes in the page itself: no install banner, no prompt.

## 3. Rulings

- **Ruling 126 — four PNG icons, drawn by the server.** Pillow renders, on
  request, from the saved appearance:

  | URL | Size | Mode | Shape |
  |---|---|---|---|
  | `/apple-touch-icon.png` | 180 | RGB, opaque | full square (iOS rounds it) |
  | `/icons/icon-192.png` | 192 | RGBA | rounded square, radius 22 % of the size, transparent corners |
  | `/icons/icon-512.png` | 512 | RGBA | as icon-192 |
  | `/icons/maskable-512.png` | 512 | RGB, opaque | full square; content inside the safe zone |

  `/apple-touch-icon-precomposed.png` serves the same picture as
  `/apple-touch-icon.png` (older iOS asks for it without a link).

- **Ruling 127 — what is on the icon.**
  - **Logo** (the club has one): the tile is `theme.light.card`; the logo
    (PNG, JPEG or WebP, alpha kept) is scaled with LANCZOS to fit the
    content box, centred. The logo is never enlarged beyond 4× its own size
    (a tiny logo stays crisp but small rather than blurry).
  - **Letter** (no logo, or a logo Pillow cannot read): the tile is
    `theme.light.accent`, the letter `theme.light.on_accent`, weight 700,
    the letter from `theming.views.first_letter(theme.club_name)`. The
    letter's *ink box* (its drawn pixels, not the line box) is fitted to
    the content box and centred, so "g", "Q" or "J" sit in the optical
    middle.
  - **Content box:** apple and icon-192/512 — at most 70 % of the size
    wide and 52 % tall; maskable — scaled so the box's diagonal is at most
    62 % of the size (inside Android's narrower circle) and at most 70 % ×
    52 % as well.

- **Ruling 128 — the club's font.** The letter uses the woff2 file of the
  club's font, chosen exactly as the round 14 share picture chooses it
  (`standard` falls back to the bundled family round 14 uses for it). The
  builder reuses the round 14 font loader; no second copy.

- **Ruling 129 — the manifest.** `/manifest.webmanifest`, content type
  `application/manifest+json`, built with `json.dumps` (never a template):

  ```json
  {"id": "/", "name": "<club name>", "start_url": "/", "scope": "/",
   "display": "minimal-ui", "lang": "<settings.LANGUAGE_CODE>", "dir": "ltr",
   "theme_color": "<theme.light.accent>", "background_color": "<theme.light.bg>",
   "icons": [
     {"src": "/icons/icon-192.png?v=<version>", "sizes": "192x192", "type": "image/png", "purpose": "any"},
     {"src": "/icons/icon-512.png?v=<version>", "sizes": "512x512", "type": "image/png", "purpose": "any"},
     {"src": "/icons/maskable-512.png?v=<version>", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
  ```

  - No `short_name`: the club name is the label; launchers shorten it.
  - `display: minimal-ui`: Android gets a light app frame with back and
    reload; iOS opens the bookmark in Safari as before. A full
    `standalone` app would hide the address bar and the browser's own
    share and back, and the links in the club's emails open in the browser
    anyway.
  - `lang` is the site's default language, not the visitor's, so every
    visitor gets the same, cacheable file (the name is not translated).
  - No service worker, no offline page: sign-ups need live numbers.

- **Ruling 130 — caching.** Every icon and the manifest are linked with
  `?v=<theme.version>`. A request whose `v` matches the current version
  gets `Cache-Control: public, max-age=31536000, immutable`; any other
  request (no `v`, an old `v`) gets `no-cache`, as `_image_response` does
  for the logo and cover. PNGs carry `X-Content-Type-Options: nosniff`.
  The server renders on every request (a 512 px icon takes milliseconds;
  browsers keep it for a year), so there is no server cache to go stale.
  All views are GET/HEAD only (`require_safe`).

- **Ruling 131 — the page head.** `signups/base.html` (member pages only;
  the admin and the emails are unchanged) adds:

  ```html
  <link rel="manifest" href="/manifest.webmanifest?v=…">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png?v=…">
  <meta name="apple-mobile-web-app-title" content="{{ club_name }}">
  ```

  The existing `rel="icon"` and `theme-color` tags stay as they are.

- **Ruling 132 — the organiser's preview.** A read-only field
  `home_screen_icons` on the appearance page, in the main fieldset after
  the club name, for view and change alike. It shows two 60 px images from
  the saved version: the apple icon in a square with 13 px rounded corners
  and the maskable icon in a circle (`border-radius: 50%`), each in a
  `<figure>` with the caption "iPhone" / "Android", `alt=""` (the caption
  says what it is). Help text: "How the club appears when members add the
  page to their phone's home screen. Shows the saved look."

- **Ruling 133 — robustness.** Logo bytes are read straight from the
  database (as `brand_logo` does). Any Pillow error while opening or
  converting the logo (`OSError`, `ValueError`,
  `Image.DecompressionBombError`) falls back to the letter. An empty club
  name gives `settings.CLUB_NAME` (as everywhere); a name without letters
  gives "?" (as the favicon).

- **Ruling 134 — scope limits.** No install button, no splash screens, no
  per-language manifest, no dark icon variants (iOS 18 tints icons itself),
  no change to the SVG favicon.

## 4. Translations (German)

New msgids, all in the admin:

| English | German |
|---|---|
| On the home screen | Auf dem Startbildschirm |
| How the club appears when members add the page to their phone's home screen. Shows the saved look. | So erscheint der Verein, wenn Mitglieder die Seite auf dem Handy zum Startbildschirm hinzufügen. Gezeigt wird das gespeicherte Erscheinungsbild. |
| iPhone | iPhone |
| Android | Android |

## 5. Tests (high level)

- Manifest: status 200, content type, JSON parses, every field of
  Ruling 129, the icon URLs carry the current version, the name follows a
  saved club name, a club name with quotes and `</script>` stays valid
  JSON, HEAD works, POST is 405.
- Icons: each URL gives a PNG of the right size and mode; apple and
  maskable corners are opaque; icon-192/512 corners are transparent and
  the centre is not; the letter icon's tile is the accent colour and the
  ink is the on-accent colour; with a logo the tile is the card colour;
  broken logo bytes fall back to the letter; the letter's ink box is
  centred (within 3 % of the size) and inside the content box; the
  maskable content lies inside the 62 % circle.
- Caching: matching `v` → immutable; no `v` or an old `v` → no-cache;
  saving the appearance changes the version in the links.
- Head: member pages have the three tags with the current version; the
  admin index and an email do not.
- Admin: the preview row shows both images and captions on the change and
  view-only pages.
- German: the four msgids, RED with the old catalogue.

## 8. Builder check amendments (binding; they win over earlier sections)

The builder check read the code and ran Pillow. The controller's rulings
on its points:

1. **Names.** Use `theming.theme.current_theme()` (cached 60 s, cleared by
   `Appearance.save()`), `theme.light.card/.bg/.accent/.on_accent`,
   `theme.club_name` (already falls back to `settings.CLUB_NAME`),
   `theme.version`, and `theme.logo_url` (None without a logo) to decide
   whether a logo exists. `first_letter` stays in `theming/views.py`.
2. **Cache headers.** Extract `_cache_headers(response, request, version)`
   from `_image_response` (Cache-Control only) and use it in the logo,
   cover, icon and manifest views. PNG icons also get `nosniff` and
   `Content-Security-Policy: default-src 'none'`, as the logo does; the
   manifest gets neither CSP nor anything else. The `v` check compares
   with `current_theme().version` (one cached read). It can lag up to 60 s
   after a save; a stale `v` only means `no-cache`.
3. **One font loader, public.** Round 15 starts after round 14 is merged.
   Its first step moves the round 14 font code out of
   `signups/share_picture.py` into a public `theming/fonts.py`:
   `stem_for(font_key)` (`FONT_FACES[key]` stem, else `"figtree"` for
   standard and unknown keys), `load(stem, subset, size, weight)`
   (lru-cached, sets the weight with `set_variation_by_axes`),
   `subset_of(text)` and the run helpers round 14 needs. The share
   picture then imports from there; its behaviour and tests do not change.
4. **Letter ink box.** Measure with `font.getmask(letter).getbbox()` at a
   probe size (400 px), compute
   `scale = min(box_w / ink_w, box_h / ink_h)` (and, for maskable, also
   `0.62·S / hypot(ink_w, ink_h)`), load the font at `round(400 · scale)`,
   measure again, and paste the rendered mask so its ink box is centred.
   Never scale the bitmap. The letter's subset file is `subset_of(letter)`,
   latin when None. If the ink box is None (a glyph the fonts lack), draw
   "?" instead.
5. **Content box.** W × H = 0.70·S × 0.52·S for every icon;
   for maskable, additionally `hypot(w, h) ≤ 0.62·S`.
   Logos: `scale = min(fit_scale, 4.0)`.
6. **Logo handling.** Read bytes only when `theme.logo_url` is set, with
   the `values_list("logo", "logo_type", "updated_at")` pattern of
   `brand_logo`. Open, `ImageOps.exif_transpose`, take frame 0,
   `convert("RGBA")`, resize with LANCZOS, `Image.alpha_composite` onto
   the tile. Any of `OSError` (includes `UnidentifiedImageError`),
   `ValueError`, `SyntaxError`, `Image.DecompressionBombError` falls back
   to the letter; `DecompressionBombWarning` is turned into that error
   with `warnings.catch_warnings()` + `simplefilter("error")` around the
   open/convert.
7. **Rounded square.** Draw the mask at 4× with
   `ImageDraw.rounded_rectangle` (radius 0.22·S at 1×) and downsample with
   LANCZOS; corners are alpha 0. Colours via `ImageColor.getrgb`.
8. **Vary.** Set `response.drop_vary = True` on the manifest and the icon
   views (signups/middleware.py drops `Vary: Accept-Language` then): their
   content does not depend on the language.
9. **Manifest response.** `HttpResponse(json.dumps(data, ensure_ascii=False),
   content_type="application/manifest+json")`; tests compare the content
   type with `startswith`. No `crossorigin` on the link.
10. **Error pages.** 404 and csrf_failure extend `base.html` and so carry
    the tags; that is correct. 500.html is standalone and stays bare.
11. **Code shape.** One `render_icon(theme, logo_bytes, kind) -> bytes` in
    `theming/icons.py` and one table
    `ICONS = {"apple": (180, "full"), "icon-192": (192, "rounded"),
    "icon-512": (512, "rounded"), "maskable-512": (512, "maskable")}`.
    One view `app_icon(request, name)`; `/apple-touch-icon.png` and
    `/apple-touch-icon-precomposed.png` are two `path()` entries on it with
    `{"name": "apple"}`; `/icons/<name>.png` takes the other three (unknown
    names 404).
12. **Admin preview.** `home_screen_icons` joins `readonly_fields`, sits
    after `"club_name"` in the main fieldset (view and change), built with
    `format_html` from `theme_from(obj).version`, and renders its help as
    `<p class="help">…</p>` inside the field.
13. **Tests.** Measure geometry on the output: the ink is the pixels that
    differ from the tile colour by more than 64 (`ImageChops.difference`,
    then `getbbox()`), with 1 px slack; centred within 3 % of S; maskable
    ink corners within `0.31·S + 1` of the centre. Letters "g", "Q", "J",
    "W" and logos 10 × 200 and 200 × 10; every font key. No pixel hashes.
    Version tests fetch the home page before and after a save and compare
    the `v` values. The manifest name test checks that a name with quotes
    and `</script>` round-trips exactly. German RED covers the two long
    msgids ("iPhone" and "Android" translate to themselves).

## 9. Review fixes

**Ruling 162 — draw only what the font has.** The unicode-ranges of the
woff2 files are wider than what the files hold: inside them, "‐" and "‑"
(U+2010, U+2011), "‼", "⁉", "‰", "†", U+FFFD and hundreds of latin-ext
letters ("Ƈ", "ƀ", …) draw the file's missing-glyph box. `theming/fonts.py`
gets a public, lru-cached `has_glyph(stem, char) -> bool`: False when
`subset_of(char)` is None or the character's mask equals the file's
missing-glyph mask (probed with a private-use character, U+E000). The icons
use it: a letter the font lacks gives "?". The share picture uses it too:
`clean_text` checks every character against the club's font stem. U+2010
and U+2011 become "-"; otherwise a character the font lacks is replaced by
its NFKC form when the font has every character of that form ("‼" → "!!",
"⁉" → "!?"), else it is dropped; spaces and control characters as before;
then doubled spaces collapse. `texts_for(session, stem)` takes the stem (by
default Figtree, the stand-in for standard) and `share_picture_png` passes
the club's.

Smaller fixes: tests pin the 22 % corner radius (where the arc crosses the
diagonal) and a letter inside a range that no file has; a logo still draws
when Pillow has no pixel limit (`Image.MAX_IMAGE_PIXELS` None).

## 10. Final review fixes

The final review measured that a small file with huge pixel dimensions made every icon request decode
it in full (about 1.2 s and 1.35 GB at 9000 × 9000 px), and that the icons' version missed some of
what they depend on.

- **Ruling 213: a logo is never too big to draw.** Uploads above 4096 px on a side are refused
  ("This logo is too large: at most 4096 × 4096 pixels. Please save it smaller."), read from the header
  only. A stored logo above 16 million pixels gives the letter icon; others are shrunk before they are
  converted.
- **Ruling 214: each icon is drawn once per version,** kept in the cache for a day.
- **Ruling 215: the version covers everything the icons depend on:** the saved look, `CLUB_NAME`,
  `LANGUAGE_CODE` and a drawing revision. The manifest has a stable address and is always revalidated;
  the icons inside it carry the version.
- **Ruling 216: the Android preview shows the inner 80 %,** as launchers do.
- **Ruling 217: the icon draws with the font it is given,** not the saved one.
- **Ruling 218: a letter the font lacks tries its base letter** ("Ō" → "O") before "?".
- **Ruling 219: a logo wider than 3:1 or taller than 1:3 gives the letter icon;** at 60 px it would be a
  sliver.
- **Ruling 220: the shared fonts say why they are safe** across threads.
