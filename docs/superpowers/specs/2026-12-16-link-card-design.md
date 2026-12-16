# Round 20: the link card — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Organisers share a session by pasting its link (with the WhatsApp message
from the share panel) into the parents' group chat. The chat shows a link
preview built from the page's Open Graph tags. Today the preview image is
the session's picture when it has one; otherwise the club's cover, else the
logo, else nothing. Most sessions have no picture, so most previews show the
same cover for every session, or a small logo, or a grey box: the preview
says nothing about *this* session, and the club colour is missing.

Research:
- WhatsApp shows a preview image when `og:image` is under 600 KB, at least
  300 px wide, with an aspect ratio of at most 4:1
  ([WhatsApp Business Platform: link previews](https://developers.facebook.com/documentation/business-messaging/whatsapp/link-previews/)).
  Community reports put the reliable limit at 300 KB, and WhatsApp caches a
  preview per image URL for a long time
  ([DEV: Open Graph image sizes, 2026](https://dev.to/grabbit/open-graph-image-sizes-and-dimensions-the-complete-2026-guide-1k16)).
- 1200 × 630 (1.91:1) is the common size that every large platform crops
  well (same source).

## 2. What families see

A link to a session without its own picture now previews as a **card in
the club's look**: the club colour, the date tile as on the club's pages,
the title in the club's font, and the time and place, with the club's
cover as a picture panel when the club has one. A session with its own
picture keeps that picture as the preview, unchanged.

## 3. Rulings

- **Ruling 178 — where the card is used.** On a session page whose session
  has no picture and is not cancelled, `og:image` is the card (with
  `og:image:width` 1200, `og:image:height` 630, `og:image:type`
  `image/jpeg` and `og:image:alt`). A session with a picture keeps it;
  a cancelled session keeps today's fallback (cover, then logo). The home
  page and other pages are unchanged.
- **Ruling 179 — the card.** 1200 × 630 px, light whatever the club's dark
  mode (as Ruling 123). With a cover: the cover fills the right 450 px,
  cropped by its focus; the left part holds the club name (small, muted),
  the date tile in the club colour, the title (up to three lines, shrinking
  as the share picture's title does, then "…"), and "14:00–16:30 · place"
  (one line, "…"). Without a cover the left 330 px are a block in the club
  colour with the date tile in it, and the right part holds club name,
  title and time line. An example session adds "Example" as the share
  picture does. The club's font (Figtree for "Standard", Ruling 117);
  characters the font lacks follow Ruling 162. No QR code (a preview is
  tapped, not scanned).
- **Ruling 180 — the file.** JPEG, quality 88, no chroma subsampling (sharp
  coloured text), progressive, under 300 KB in the worst case (a busy cover,
  the longest title).
- **Ruling 181 — the address carries a version.** The card's URL is
  `/s/<public_id>/card-<version>.jpg`. The version is the first 12 hex
  digits of a SHA-256 over what the card shows: title, start, end, place,
  example flag, the look fields, the logo's and the cover's change times,
  the language code and a renderer constant. A changed session or look gives
  a new URL, so chat apps fetch a new preview instead of their cached one.
  The view always draws the current card. A request with the current version
  gets `Cache-Control: public, max-age=31536000, immutable`; an old version
  gets the current card with `public, max-age=300`.
- **Ruling 182 — cheap for crawlers.** The drawn bytes are kept in Django's
  cache under the session and version for a day, so a burst of preview
  fetches draws once. Unknown public IDs and cancelled sessions give 404.
- **Ruling 183 — words.** The installation's language (Ruling 122).
  `og:image:alt`: "<title> – <weekday>, <date>, <start>–<end>".

## 4. Translations (German)

None new expected: the card reuses the share picture's texts ("Example",
the date formats). If the alt text needs a new msgid, it follows the
session page's description pattern.

## 5. Tests (high level)

- Meta tags: card URL and sizes on a session page without a picture;
  the photo kept with a picture; cancelled → cover/logo fallback.
- Version: changes with title, start, place, example flag, a look field,
  a new logo or cover, the language; not with the description or the
  capacity. Old version → current card, short cache; current → immutable.
- The image: 1200 × 630 JPEG, under 300 KB with a busy cover and the
  longest title in every font; the panel and the block in the right places;
  the date tile in the club colour; light whatever the dark mode.
- The cache: a second request does not draw again.
- 404 for an unknown or cancelled session.
- German texts on the card under an English browser.

## 6. Out of scope

A card for the home page (the cover serves it); per-platform sizes; a card
for sessions with their own picture.

## 8. Builder check amendments (binding; they win over earlier sections)

The builder read the code at 0e65800 (rounds 14 and 15 merged) and found the following.

- **§8.1 Reuse by refactor, not by copy.** The share picture is tied to 1080 × 1350
  (`signups/share_picture.py`: `_cropped` fits to `(WIDTH, height)`, `_title_options` to
  `TITLE_WIDTH`, `_tile` reads `lay.tile` and the global tile size, `_top_picture` prefers the session
  picture). Split out, with the poster's output byte-identical (the existing share-picture tests prove
  it): `cover_bytes()`; `_cropped(data, size, focus, anchor_x)`; `_title_options(title, stem, width)`;
  `_tile(..., box)`. The card lives in a new `signups/link_card.py` and reuses `clean_text`,
  `texts_for(session, stem)`, `_wrap`, `_clipped`, `shorten`, `_balanced`, `_draw_line`, `_rounded`,
  `_rgb`, `_radius`, `stem_for(Appearance.load().font)` and `theming.fonts` unchanged. It has its own
  constants; no poster numbers copied.
- **§8.2 Time line.** `"{start}–{end} · {place}"`, built in `link_card.py` with
  `date_format(localtime(...), "H:i")` under `translation.override(settings.LANGUAGE_CODE)`, then
  `clean_text`; no " · " when the place is empty; `shorten()` to the text width. Weekday and date appear
  on the tile and in the alt text only.
- **§8.3 Geometry.** The tile sits beside the title, as on the poster. Padding 56. Club name 30 px,
  weight 700, `palette.muted`. Title sizes 64, 58, 52, 48, weight 800, up to three lines, using
  `_title_options`' three groups (whole words, hyphenated, clipped) at the card's width; every option
  fits 630 px. Time line 34 px, weight 500. With a cover: cover panel x 750–1200; text column x 56–710;
  title width 450 (710 − 56 − 176 − 28). Without a cover: colour block x 0–330 with the tile centred in
  it; text from x 378; title width 766. The text stack is centred vertically.
- **§8.4 Tile colours.** With a cover the tile is `palette.accent`, as on the poster. Without one the
  block is `palette.accent` with the poster's soft rings, scaled, and the tile is `palette.bg` with
  its text in `palette.accent`, so the tile shows on the block. Pixel tests cover both.
- **§8.5 Light palette.** The card uses `current_theme().light`; dark mode is never read.
- **§8.6 Version.** The first 12 hex digits of SHA-256 over the NUL-joined `session.title`,
  `localtime(starts_at).isoformat()`, `localtime(ends_at).isoformat()`, `place`, `is_example`,
  `theme.version`, `settings.LANGUAGE_CODE` and `CARD_RENDERER = 1`. `theme.version` covers accent,
  font, corners, cover, cover focus and club name. Every Appearance save changes it, so a welcome-text
  save also gives new card URLs; that is accepted. The logo is not drawn and not an input. Lives in
  `signups/pictures.py` as `card_version(session, theme)` and `card_url(session, theme)`.
- **§8.7 Route and headers.** `path("s/<str:public_id>/card-<str:version>.jpg", views.session_card,
  name="session_card")`, `@require_safe`. Current version: `public, max-age=31536000, immutable`, an
  `ETag` of the version, 304 on a matching `If-None-Match`. Any other version: the current card with
  `public, max-age=300`. Always `X-Content-Type-Options: nosniff`, `Content-Security-Policy:
  default-src 'none'`, `Content-Language`, and `response.drop_vary = True` as the manifest does. No
  `Content-Disposition`.
- **§8.8 What is served.** Unknown public ID and cancelled session: 404 (a chat preview of a cancelled
  session may stay stale; accepted). Past sessions and sessions with a picture are served (only the
  page decides which image it names). The card draws only title, time, place, date, club name and the
  example badge, all public on the page; never the fee, capacity, description, picture, link or counts.
- **§8.9 Example badge.** A small framed badge with the word "Example" under the time line, reusing an
  existing msgid if one fits (else new msgid "Example", German "Beispiel"). If it does not fit, it is
  dropped rather than the title shrunk.
- **§8.10 The file.** Baseline JPEG (some scrapers handle progressive badly; this replaces
  "progressive"), `quality=88, subsampling=0, optimize=True`, no ICC profile, RGB. If the bytes exceed
  300 000, retry at 82, 76, 70; if 70 still exceeds, draw the no-cover layout.
- **§8.11 Cache and threads.** Key `link-card:<public_id>:<version>`, a day. One module-level lock
  around check-draw-store, with the cache checked again inside it, so a burst (gunicorn: 1 worker,
  4 threads) draws once and no two threads share a FreeType face mid-draw. The database is read before
  the lock. The default local-memory cache stays: a club has few sessions shared at once, and Django
  culls it. Measure a draw and record the time in the report.
- **§8.12 Head tags.** `_meta.html` gains `og:image:type`. `session_detail.html` gets a middle branch:
  no picture and not cancelled → `image=site_url|add:card_url`, 1200, 630, `image/jpeg`, `card_alt`.
  The view puts `card_url` and `card_alt` in the context only then. No `og:image:secure_url`.
- **§8.13 Alt text.** Built in the view under `translation.override(settings.LANGUAGE_CODE)`:
  "<title> – <weekday>, <date>, <start>–<end>" from `date_format`; not passed through `clean_text`
  (it is text, not pixels).
- **§8.14 German.** §4 becomes: every msgid the card uses is named with its German; a new one gets
  German in the same commit wave (no ß, Sie, "Anlass").
- **§8.15 Tests.** In place of §5:
  - Meta: without a picture, exactly one `og:image`, equal to `SITE_URL` + the card URL, with width
    1200, height 630, type `image/jpeg` and the §8.13 alt; with a picture, the picture and no card URL;
    cancelled, cover then logo.
  - Version: a table changing one input at a time (title, start, end, place, example flag, an
    appearance save, the language) gives a new version; description, capacity, fee and a new sign-up
    do not.
  - Headers: current version immutable with ETag and 304; old version 300 s and the current bytes;
    no `Vary`.
  - Image: 1200 × 630, JPEG, not progressive, at most 300 000 bytes with a noise cover, each of the
    four fonts and a 100-character title with a wide word and characters the font lacks.
  - Geometry: tile-centre colour per §8.4; cover panel at x 750–1200 (two-colour test cover); block at
    x 0–330 without a cover; identical bytes with dark mode set.
  - Cache: a counting stub of the draw: two requests draw once; eight threads on a fresh version draw
    once.
  - 404 for unknown and cancelled; 200 for a past session and one with a picture.
  - Language: `LANGUAGE_CODE="de"` with `Accept-Language: en` draws the German weekday.
  - Nothing private: fee, description and capacity are not among the texts passed to the draw.
- **§8.16 First fetch.** A chat app fetches the page, then the image, so the first fetch of a new URL
  draws; the lock keeps that to one draw. No background warming.

## 9. Final review follow-ups (binding)

The final review at b855c8e found no Critical or Important defects. Four
small ones are worth fixing:

- **Ruling 258 — no card without its title.** A title in a script the
  card's font lacks (Cyrillic, Arabic) or made only of emoji drew a card
  with an empty title column. The page uses the card only when the card can
  draw at least half of the title's letters; otherwise it falls back to the
  cover or logo preview as before.
- **Ruling 259 — the place gets its own line.** When "time · place" does
  not fit on one line, the place moves to its own line under the time, in
  the muted colour, and only that line is shortened. Ordinary Swiss places
  ("Turnhalle Schulhaus Sonnenberg") then show whole.
- **Ruling 260 — the database is read before the lock.** The cover's bytes
  and the club name are read before the drawing lock (the club name from
  the theme the version was computed from), as §8.11 says.
- **Ruling 261 — the alt text says what the card shows.** It adds the place,
  and starts with "Example:" for example sessions: "%(title)s –
  %(weekday)s, %(date)s, %(start)s–%(end)s, %(place)s".
