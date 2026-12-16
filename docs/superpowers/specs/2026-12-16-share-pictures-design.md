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
