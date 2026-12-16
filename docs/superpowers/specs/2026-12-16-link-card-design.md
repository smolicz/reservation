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
