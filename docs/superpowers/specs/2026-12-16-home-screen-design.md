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
| How the club appears when members add the page to their phone's home screen. Shows the saved look. | So erscheint der Verein, wenn Mitglieder die Seite auf dem Handy zum Startbildschirm hinzufügen. Gezeigt wird das gespeicherte Aussehen. |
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
