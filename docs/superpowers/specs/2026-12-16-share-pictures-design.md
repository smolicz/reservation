# Round 14: pictures for sharing — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Clubs spread a session in two ways: a poster on a notice board (school,
kindergarten, shop) and a message in WhatsApp groups. Both look plainer
than the session page:

1. **The poster has no picture.** Ruling 15 (round 4) kept pictures off the
   poster to save ink. A poster with a picture draws far more eyes on a
   crowded notice board, and the organiser chose the picture for exactly
   that reason. Ink is a real concern for families printing at home.
2. **WhatsApp gets a link, not a picture.** The share panel offers a
   message and a link. The link preview shows the session picture, but
   small, and in WhatsApp Status, Instagram or a printed newsletter a link
   preview does not exist: organisers screenshot the session page or make
   a picture by hand in Canva.

Research:
- Event platforms draw a picture from the event's details when the
  organiser has none: Luma "will generate one for you with the details of
  your event" ([Luma help](https://help.luma.com/p/updating-social-images)).
- 1080 × 1350 (4:5) is the standard portrait size of Instagram's feed and
  the tallest ratio every publishing path accepts
  ([Buffer](https://buffer.com/resources/instagram-image-size/)); stories
  want 9:16 ([Meta](https://developers.facebook.com/documentation/instagram-platform/sharing-to-stories)),
  where a 4:5 picture sits on a coloured background. WhatsApp shows the
  whole picture in chats. One 4:5 picture serves chats, the feed and print.
- The Web Share API can hand a file to WhatsApp on phones
  (`navigator.canShare({files})`), with a download as the fallback.
- Pillow 13 with FreeType 2.14 and raqm renders the self-hosted variable
  woff2 fonts of round 12, including their weight axis (checked here).

## 2. What organisers see

- **Poster:** a session with a picture gets a picture band under the club
  bar. The poster toolbar (screen only) has a link **Print without
  picture** (and back: **Print with picture**). The QR code shrinks toward
  its 5 cm minimum to keep one A4 page.
- **Share panel:** a new row **Picture**, with a small preview of the
  share picture, a button **Share picture** (phones that can share files)
  and a button **Download picture (PNG)**.
- **The share picture** (1080 × 1350 PNG), in the club's colours and font:
  1. the session picture across the top (else the club cover, else a
     block in the club colour), with the club name on a small white plate
     in its top left corner;
  2. a date tile in the club colour and the title beside it;
  3. one line with weekday, date and time, one line with the place;
  4. at the bottom, "Sign up now" with the short link, and the QR code.

## 3. Rulings

- **Ruling 113 — the poster shows the session picture (Ruling 15
  revisited).** A band 50 mm high across the poster's content width,
  between the club bar and the title, cropped with the picture's focus
  (`object-position`), with the theme's corner radius. Only the session's
  own picture: the club cover is the club's look, the poster is about the
  session. The large picture (1600 px) gives about 225 dpi at 180 mm.
- **Ruling 114 — ink saving is one link away.** The toolbar link toggles
  `?picture=0`. The state lives in the URL, so **Print** prints what is on
  screen and a bookmark keeps the choice. No setting is stored. Without a
  session picture there is no link.
- **Ruling 115 — one A4 page, always.** The QR box already takes the free
  height between 5 cm and 8 cm; the band takes its height from that. The
  controller checks in Chromium's print to PDF that the longest realistic
  poster (two-line title, 300-character description, fee, example notice,
  picture) is one page.
- **Ruling 116 — the share picture is drawn on the server with Pillow.**
  No browser on the server, no external service. 1080 × 1350 PNG.
  Drawn per request (about 0.2 s); organisers only. Not cached: a change
  to the session shows at once.
- **Ruling 117 — the club's font, with a stand-in for "Standard".** The
  picture uses the club's self-hosted font (round 12) at the weights the
  page uses (title 800, text 500/600). "Standard" means each device's own
  letters, which the server does not have: it uses Figtree (Modern), the
  most neutral of the four.
- **Ruling 118 — characters the fonts lack are left out.** The latin and
  latin-ext files cover Western and Central European text. A character in
  neither unicode-range (emoji such as 🏮, other scripts) is dropped from
  the picture, and doubled spaces collapse. The pages still show it. Each
  character is drawn with the subset file whose unicode-range holds it
  (`FONT_SUBSETS` from round 12).
- **Ruling 119 — long titles shrink, then wrap, then end in "…".** The
  title starts at 76 px and shrinks in steps to 56 px to fit three lines;
  beyond that the third line ends in "…". The place line is one line,
  ending in "…" if needed.
- **Ruling 120 — share where the phone can, download everywhere.** The
  **Share picture** button is hidden until `navigator.canShare` accepts a
  PNG file; it fetches the picture and opens the phone's share sheet with
  the file (title: the session title). **Download picture (PNG)** is a plain
  link with `download` (file name `<club-slug>-<public_id>.png`, ASCII).
- **Ruling 121 — not for cancelled sessions.** The share panel of a
  cancelled session already offers only the cancellation notice; the
  picture URL answers 404 for a cancelled session. Example sessions get the
  picture with an "Example: this session does not take place." line, as
  the poster does.
- **Ruling 122 — the picture is in the installation's language,** as the
  poster is (members read it).
- **Ruling 123 — the picture is light.** Paper and chats are light; the
  picture uses the light palette whatever the club's dark mode setting.

## 4. Design details

### 4.1 Poster

- Context: `picture_url` (large) and `picture_position` when the session
  has a picture, unless `request.GET.get("picture") == "0"` or the session
  is cancelled.
- Markup: `<img class="poster-picture" src=… alt="{{ picture.description }}"
  width height style="object-position:…">` after the club bar.
- CSS: `.poster-picture { display:block; width:100%; height:50mm;
  object-fit:cover; margin-top:6mm; border-radius:var(--radius); }`.
- Toolbar: `<a href="?picture=0">Print without picture</a>` or
  `<a href="?">Print with picture</a>` beside the back link.

### 4.2 Share picture

- Module `signups/share_picture.py`: `share_picture_png(session) -> bytes`.
- Layout (px, canvas 1080 × 1350, light palette of the theme):
  - Picture area: 0–620 high. Session large picture, else cover large
    picture, cropped to 1080 × 620 by the focus (top / middle / bottom
    picks the vertical anchor 0 / 0.5 / 1). Else a block in the accent
    colour with the club name centred in the on-accent colour.
  - Club plate: top-left at (48, 48), white, radius 20 (or 0 for square
    corners), padding 18 × 28, the club name in the text colour, 34 px,
    weight 700, one line, "…" if wider than 984 px.
  - Content: padding 64. Date tile 176 × 196 at (64, 684), accent fill,
    on-accent text: weekday (30 px, 700, upper case), day (88 px, 800),
    month (30 px, 600). Title to the right (x 272, width 744), Ruling 119.
  - Facts below the taller of tile and title, 40 px gap: "Saturday,
    19 December · 10:00–11:30" and the place, 38 px, weight 500, text and
    muted colours.
  - Example line (example sessions only), 32 px, weight 700.
  - Bottom block (bottom padding 64): QR 232 × 232 at the right on white
    with its quiet zone; at the left "Sign up now" (52 px, 800) and the
    short link without scheme (34 px, 500, muted), wrapped before `/s/`.
- Corners follow the club's corner setting for the tile and plate.

### 4.3 Admin

- URL `admin:signups_session_share_picture` →
  `/admin/signups/session/<pk>/share.png`, `admin_view`, the poster's
  permission rule, 404 for cancelled sessions, `Content-Type: image/png`,
  `Cache-Control: no-store`.
- Share panel row: label **Picture**; `<img>` preview 216 × 270,
  `loading="lazy"`, alt "Preview of the share picture"; the two buttons.
- JS in the existing share script: a `[data-share-file]` button, hidden;
  shown when `navigator.canShare?.({files: [new File([""], "x.png",
  {type: "image/png"})]})` is true; on click it fetches the URL, builds a
  File and calls `navigator.share({files, title})`. An AbortError (the user
  closed the sheet) is silent; other errors fall back to the download.

### 4.4 Translations (German)

| English | German |
|---|---|
| Print without picture | Ohne Bild drucken |
| Print with picture | Mit Bild drucken |
| Picture (share panel label) | Bild |
| Share picture | Bild teilen |
| Download picture (PNG) | Bild herunterladen (PNG) |
| Preview of the share picture | Vorschau des Bildes zum Teilen |
| Sign up now | Jetzt anmelden (exists) |

## 5. Tests (high level)

- Poster: band with the large URL and position; `?picture=0` removes it
  and flips the link; no picture → no band, no link; cancelled → none.
- Share picture: 200 PNG 1080 × 1350 for an organiser; 403/302 for
  others; 404 cancelled; with and without session picture, cover, logo;
  every font choice renders (Standard uses Figtree); an emoji title draws
  without error and the emoji is dropped (unit test of the text filter);
  a 200-character title fits (last line ends in "…"); pixel checks: the
  tile area has the accent colour, the bottom right has the QR's dark
  modules, the top left plate is white.
- Share panel shows the row with both buttons and the preview; not for a
  cancelled session.
- German strings (RED with the old catalogue).

## 8. Builder check amendments (binding; they win over earlier sections)

- **8.1 Every font object gets its weight.** The files' default weight is
  their lightest (Nunito 200, Figtree 300). Each `ImageFont.truetype` is
  followed by `set_variation_by_axes([weight])` (one axis, Weight, in all
  four files). Font objects are cached with `functools.lru_cache` on
  `(stem, subset, size, weight)`.
- **8.2 The font key.** `Theme` has no font key. Read
  `Appearance.load().font` (cached); "standard" and unknown values use
  `FONT_FACES["modern"]` (Ruling 117). Add no field to `Theme`.
- **8.3 Reading pictures.** `Appearance.load()` defers the cover bytes: read
  them with `Appearance.objects.filter(pk=1).values_list("cover_large",
  flat=True)` as `theming/views.py` does; the focus is
  `Appearance.load().cover_focus`. Session pictures: metadata with
  `SessionPicture.objects.defer("large", "small")`, the `large` bytes in a
  second `values_list` query; never `session.picture` (it loads both byte
  fields). A small helper in `signups/pictures.py` serves the poster and the
  share picture. Pictures are scaled with LANCZOS and cover-cropped
  (upscaling allowed), the vertical anchor from the focus (top 0, middle
  0.5, bottom 1).
- **8.4 Colours and corners.** The light palette (`theme.light`, always
  built) gives hex colours: canvas `bg`, plate `card`, text `text`, facts
  `muted`, tile `accent` / `on_accent`. The radius is
  `int(theme.radius[:-2]) * 2` (square 8, soft 20, round 36 px). Never use
  `Theme.css`.
- **8.5 A layout that cannot collide.** The bottom block is fixed: QR box
  232 × 232 at (784, 1054), "Sign up now" and the link at the left from
  y 1090. Everything above must end by y 1030. Layouts are tried in this
  order until the facts end by 1030: picture height 600 then 520 then 440;
  within each, title sizes 76, 68, 62, 56 px with up to three lines. If none
  fits, the smallest picture with the title at 56 px on two lines ending in
  "…". Facts use the full content width (952 px), one line each ("…" if
  needed). A test draws the worst case (German, 200-character title,
  100-character place, example line) and checks the layout's computed
  bottom is ≤ 1030.
- **8.6 QR at an exact size.** New `qr_image(data, size) -> Image` in
  `signups/qr.py`: module scale `size // (modules + 2 * QUIET_ZONE)`, drawn
  from the code's matrix with whole-pixel modules, centred on a white
  `size × size` square.
- **8.7 Text clean-up and font routing (Ruling 118).** NFC first; drop
  characters of category Cc, Cf, Cs, Co and every character outside both
  subsets' unicode-ranges; collapse spaces. Route each base character to
  the subset whose range holds it (latin first); a combining mark (Mn)
  stays with the run of the character before it. Draw run by run, advancing
  by `getlength`. Applies to the title, the club name and the place.
- **8.8 Dates and times.** Under `translation.override(settings.LANGUAGE_CODE)`
  and `timezone.localtime`: the facts line is `date_format(start, "l")`,
  `date_format(start, "DATE_FORMAT")` and `H:i–H:i`, as `signups/sharing.py`
  builds it; the tile uses `D` (upper-cased after translation), `j` and `M`
  as `_date_tile.html` does. No new msgids for dates.
- **8.9 Existing msgids.** "Sign up now", "Example: this session does not
  take place." and "Picture" exist; reuse them. New: "Print without
  picture", "Print with picture", "Share picture", "Download picture
  (PNG)", "Preview of the share picture".
- **8.10 Poster band.** CSS: `.poster-picture { display:block; width:100%;
  flex:0 100 50mm; min-height:30mm; object-fit:cover; margin-top:6mm;
  border-radius:var(--radius); }`. With flex-shrink 100 the band gives up
  its height before the description clips; the QR keeps its minimum. The
  controller checks the longest poster in Chromium's print to PDF (one
  page, description not clipped). Ruling 113's resolution: about 225 dpi
  for landscape pictures, at least 75 dpi for the tallest (1:3) ones.
  `alt` is the picture's description, empty when it has none.
- **8.11 Download name.** `slugify(club_name)` (or "session" when empty)
  + "-" + public_id + ".png". The view sends
  `Content-Disposition: inline; filename="…"`, `Cache-Control: no-store`,
  `Content-Language` and `X-Content-Type-Options: nosniff`; the panel's
  link has `download="…"` with the same name from the change form context.
- **8.12 Share script.** In `signups/static/signups/admin-share.js` (ES5,
  `var`, no `?.`): the share-file code runs before the clipboard check's
  early return (hoist `say()`/`status`). The `[data-share-file]` button stays
  hidden unless `window.File && navigator.canShare && navigator.canShare(
  {files: [new File([""], "x.png", {type: "image/png"})]})`. Then the
  script prefetches the picture once into a File; the click calls
  `navigator.share({files: [file], title: …})` synchronously inside the
  gesture (Safari requires it). On an error other than AbortError it
  clicks the download link. No "http" text in the script or templates.
  Two renders per change-page view (preview and prefetch) are accepted.
- **8.13 Tests.** The poster permission tests (`tests/test_poster.py`) add
  the new URL; the share button uses `data-share-file`, never `data-copy`
  (`tests/test_sharing.py` counts `data-copy`); the poster template keeps
  no "http" text. Helpers: `tests/factories.py` `make_picture`,
  `jpeg_bytes`; the cover helper `with_cover` in `tests/test_cover.py`.
- **8.14 Corrections.** The logo is not drawn (the plate shows the club
  name): drop "logo" from §5. Pin the URL behaviour: 302 to the login for
  anonymous, 403 without view or change permission, 404 for cancelled.
  The link line strips the scheme and breaks before "/s/" like the
  poster's `link_head` / `link_tail`.

## 9. After the task reports

**Ruling 125 — the poster picture never costs text.** The Task 1 build
showed that the 30mm minimum in §8.10 clips the fee and the description on
paper when the title runs to three lines and the description and fee are at
their longest. The band is therefore a wrapper, `<div class="poster-picture">`,
with the picture inside at full width and height. On screen it keeps
`flex: 0 100 50mm; min-height: 30mm`. In print the existing `.sheet > *
{ flex-shrink: 0 }` would stop it shrinking, so a more specific print rule
gives it `flex-shrink: 100; min-height: 0`, and the wrapper is a size
container: `@container (max-height: 25mm)` hides the picture. A band squeezed
below 25mm leaves white space rather than a sliver. Short and normal posters
keep a band of 30–50mm.

## 10. Final review fixes

The final review measured the poster in Chrome (print and screen) and found
that Ruling 125 still cost text and hid the picture on ordinary posters. The
rulings below replace the sizes in Ruling 125. A re-measurement after the
fixes (an A4 PDF from Chrome, five cases from a one-line title to the longest
title with the example notice, a 300-character description and a long fee)
gave one page each time, and the same band height on a wide screen as on paper.

**Ruling 158 — the gap above the picture belongs to the band.** The wrapper
has no margin; the picture inside has `margin-top: 6mm; height: calc(100% -
6mm)`, and the band is `flex: 0 100 56mm; min-height: 36mm`. A band that gives
way takes its gap along, so a squeezed band no longer leaves 6mm of text space
empty. The container query that hides the picture is `max-height: 31mm`
(a 25mm picture), as before.

**Ruling 159 — on a wide screen the preview is the printed page.** From
53rem (the width where the preview sheet is a full 210mm), the sheet is 296mm
high with 15mm padding and clips, so its content box is the printed 266mm.
The shrink rules (band first, then the details) and the 44pt / 30pt titles
live in one block, `@media print, screen and (min-width: 53rem)`, so paper and
preview cannot drift apart. Narrower screens show a readable approximation that
grows with its content; phones do not print posters.

**Ruling 160 — beside a picture the description keeps 6 lines.** A
2-line title with a 300-character description used to leave the band at 26mm,
so the picture printed as white space. With a picture the description is
clamped to 6 lines (4 under a long title); the toolbar's "Print without picture"
gives the 9 (5) lines back. The long-title clamp now uses `h1.long ~ .info`, so
it also holds with the example notice between the title and the details.

**Ruling 161 — the picture is shared with its message.** The share sheet gets
the WhatsApp message as `text` beside the picture where `navigator.canShare`
accepts both, so the sign-up link arrives tappable: a QR code cannot be
scanned on the phone that shows it. Otherwise the picture goes alone.

Smaller fixes: the toolbar keeps its links together at the left and the Print
button at the right (the toggle was centred by `space-between`); a "…" cut no
longer drops a last word that fits; a view-level test pins Ruling 122 (an
English browser still gets the German picture).

Deferred: the greedy wrapping of clipped titles (a product call, not a bug);
the worst-case draw time (about 0.57 s, twice per change-page view) is
accepted as §8.12 says; characters inside a font's range that the file lacks
(U+2010, U+2011, ‼) are fixed with the shared font module of round 15
(Ruling 162 below).

**Ruling 162 (round 15) — the picture draws only what its font has.** The
characters inside a font's range that the file lacks are fixed with the
shared font module: `clean_text` checks each character against the club's
font stem with `theming.fonts.has_glyph`. "‐" and "‑" (U+2010, U+2011)
become "-"; another character the font lacks becomes its NFKC form when the
font has all of it ("‼" → "!!", "⁉" → "!?"), else it is dropped; spaces,
controls and doubled spaces as before. `texts_for(session, stem)` takes the
stem and `share_picture_png` passes the club's. Details in the home-screen
spec, §9.
