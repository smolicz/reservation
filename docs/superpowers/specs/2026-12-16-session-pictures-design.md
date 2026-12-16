# Pictures for sessions

Round 4. Rounds 1 to 3 gave the club its own look: colour, font, corners, logo, welcome text, colours from the logo. Every session still looks the same, though: a date tile and some text. Event pages that people want to open have a picture. This round lets organisers add one picture per session.

## Why

- A picture says "forest afternoon" or "lantern crafting" faster than any title. Parents scrolling the list find the session they want sooner.
- Sessions are shared in WhatsApp groups (round 2). WhatsApp shows a large preview image when the page names one (`og:image`). Today the preview shows the club logo, or nothing.
- Organisers take these pictures on their phones. Phone photos are large (3 to 12 MB) and carry the place they were taken (GPS) in their metadata. Pictures of children's events must not publish where a family lives.

## Non-goals

- One picture per session. No gallery, no cropping tool, no filters.
- No picture on the poster or in emails (Ruling 15).
- No media directory or file storage. Pictures live in the database, like the logo.
- No new member-side script.

## 1. Storing pictures

- **Ruling 13:** add Pillow as a runtime dependency (`pillow>=11`). Round 3's non-goal was "no image library on the server". That fitted reading colours in the browser. Pictures are different: only the server can be trusted to remove location data and to shrink a 12 MB photo when the organiser's browser runs no script. Cost: one well-maintained dependency with wheels for every platform the Docker image uses.
- A new model `SessionPicture` in `signups/models.py`:
  - `session`: `OneToOneField(Session, primary_key=True, related_name="picture", on_delete=CASCADE)`;
  - `large`, `small`: `BinaryField` (JPEG bytes);
  - `width`, `height`: size of `large` in pixels; `small_width`, `small_height`: size of `small`;
  - `focus`: `top` / `middle` / `bottom`, default `middle`, which part stays visible when a frame crops the picture;
  - `description`: text for people who cannot see the picture, at most 200 characters, may be empty;
  - `updated_at`: `auto_now`.
- **(call)** Picture bytes live in their own table, so a query for sessions never reads them. No page reads `large` or `small` except the picture URL itself. A test captures the SQL of the session list and the session page and checks that neither column is selected.
- **Processing** happens in `signups/pictures.py`, `process(data: bytes) -> ProcessedPicture`. It raises `PictureError` with a translated message:
  1. More than 10 MB: "The picture can be at most 10 MB."
  2. Not a JPEG, PNG or WebP by its content (Pillow's detected format, not the file name): "Choose a JPEG, PNG or WebP picture." A file Pillow cannot open at all gets the same message.
  3. More than 40 million pixels, checked before decoding: "The picture has too many pixels (at most 40 megapixels)." Pillow's decompression-bomb error maps to this message too.
  4. Turn the picture upright from its EXIF orientation (`ImageOps.exif_transpose`).
  5. Smaller than 480 × 270 pixels after turning: "The picture is too small. It needs to be at least 480 × 270 pixels."
  6. Colours: a picture with an embedded colour profile (iPhone photos use Display P3) is converted to sRGB. If the conversion fails, the picture is used without it.
  7. Transparency is flattened onto white. Animated pictures keep their first frame.
  8. `large`: fits inside 1600 × 1600, never enlarged, JPEG quality 82, progressive, optimised.
  9. `small`: made from `large`, fits inside 640 × 640, never enlarged, JPEG quality 80.
- **(call)** Nothing from the original file's metadata survives: no EXIF (GPS, camera, date), no XMP, no comment (Pillow copies a JPEG comment into the output unless told not to), no colour profile. Output is plain sRGB JPEG. Tests check a JPEG carrying GPS EXIF, a sideways (orientation 6) photo, a P3-tagged picture, a transparent PNG, and each error.

## 2. The organiser's session form

- **(call)** The session form (add and change) gets a "Picture" section after the session fields and before "Share", with:
  - **Picture**: a file field, `accept="image/jpeg,image/png,image/webp"` (iPhones then send HEIC photos as JPEG). Help: "JPEG, PNG or WebP, up to 10 MB. It is made smaller and its location data is removed. Everyone with the link sees it: choose a picture without recognisable children, or ask their parents first."
  - **Description of the picture**: help "For people who cannot see the picture. Leave empty if it only decorates."
  - **Focus**: "Top", "Middle", "Bottom", with the help "Which part stays visible when the picture is cropped."
  - **Remove picture**: a checkbox, shown only when the session has a picture.
- When the session has a picture, the section shows it the way members see it: the wide frame of the session page and the square of the session list, both cropped with the chosen focus. A small script (`signups/static/signups/admin-picture.js`, under 1 KB) moves the crop as soon as the Focus choice changes. Without JavaScript they show the saved focus.
- A new upload replaces the picture. Uploading and ticking "Remove picture" together keeps the new upload, as with the logo.
- Errors from processing show on the Picture field like any other form error. Nothing is saved: the session's other changes are not saved either.
- Description and focus are saved with the picture. Changing only them, without uploading, updates the existing picture's row without changing its `updated_at` (the bytes did not change, so cached copies stay valid). Without a picture they are ignored. An empty focus means "unchanged" (middle for a new picture), so forms that do not send it keep working.
- **(call)** Adding, replacing or removing a picture never sends the "session changed" email. Members are told about time and place changes only (round 1 rule).

## 3. The picture URL

- `GET /s/<public_id>/picture/<size>.jpg`, `size` is `small` or `large`; named `session_picture`. 404 for an unknown session, a session without a picture, or another size.
- It loads only the requested column plus `updated_at`, in one query.
- Caching mirrors the logo: with `?v=<version of updated_at>` it is `public, max-age=31536000, immutable`; with a missing or old version, `no-cache`. `Content-Type: image/jpeg`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'`.
- Pictures of cancelled sessions are served too: the cancelled page still shows its picture.

## 4. Member pages

- **Session list (home).** **(call)** A card whose session has a picture shows it. On screens narrower than 26rem (phones, and larger screens with large text) it is a strip across the top of the card, 3:1. From 26rem up it is a square at the end of the card, after the text: 5.5rem wide, 7rem from 40rem up, and the card no longer wraps (Ruling 19). Corners follow the theme radius. It is cropped with the session's focus (`object-position: center top|center|bottom`). `alt=""`: the title next to it already names the session (Ruling 14). It uses `width`/`height` attributes, `loading="lazy"` and `decoding="async"`, and the `small` file. Cards without a picture look exactly as before.
  - The list query stays one query. Picture facts come through annotations on a LEFT JOIN, never the bytes. The home page's total query count does not change (existing test: 6).
- **Session page.** **(call)** A picture sits above the title in a 16:9 frame, full content width, theme corners, cropped with the focus. `srcset` offers `small` and `large` with their real widths. `sizes` matches the content column. It has `fetchpriority="high"` and no lazy loading. Its alt text is the description, or empty.
  - A cancelled session's picture is shown in greyscale, so it does not invite people to come.
  - The confirmation, sent and manage pages show no picture: they stay short.
- **Moving between them.** The thumbnail and the session page's picture share `view-transition-name: pic-<public_id>` and `view-transition-class: session-picture`, set inline, like the date tile in round 3. The old and new snapshots are drawn with `object-fit: cover`, so the square grows into the wide frame without stretching. This is inside round 3's `prefers-reduced-motion: no-preference` block. Browsers without view-transition classes still animate, slightly stretched.
- **Link previews.** **(call)** A session page with a picture names it as `og:image`: absolute, the `small` file (640 px) with its version (Ruling 18), plus `og:image:width`, `og:image:height` (the small file's real size), `og:image:alt` (when described), and `twitter:card` `summary_large_image`. Other pages keep the logo as today.
- No new member script. `site.css` grows by at most 1 KB.

## 5. Sample data

- **Ruling 16:** `manage.py demo` gives every example a simple drawn picture, made with Pillow when the examples are created: flat shapes in soft colours (gym: balls; forest: hills and trees; lanterns: glowing circles at night; playground: sun and hills; flea market: bunting). They go through the same processing as uploads. No photos are shipped: none of ours could be licensed, and drawings make clear these are samples. Cost: about 80 lines of drawing code, and the demo takes a moment longer.
- `demo --remove` removes them with their sessions (cascade).

## 6. Words and documentation

- Every new text in German (Swiss, "ss", formal "Sie"): "Bild", "Beschreibung des Bildes", "Bildausschnitt" with "Oben", "Mitte", "Unten", "Bild entfernen".
- README: a paragraph under "Your first session" about adding a picture, what happens to it (made smaller, location removed, public), and the advice about children.

## Rulings

- **Ruling 13:** Pillow becomes a runtime dependency (see section 1).
- **Ruling 14:** list thumbnails are decorative (`alt=""`); only the session page's picture carries the description. A screen-reader user hears each card's title once, not "Picture of …" in every card.
- **Ruling 15:** no picture on the poster or in emails this round. The poster's A4 layout already balances title, facts and an 8 cm QR code, and colour photos cost ink. Emails avoid images other than the logo, which many mail apps block. Recorded as an idea for later.
- **Ruling 16:** sample sessions get drawn pictures (see section 5).
- **Ruling 18:** link previews use the 640 px `small` file, not the 1600 px one. WhatsApp is widely reported to drop preview images above about 300 KB, and a 1600 px photo is often larger. 640 px still gives the large preview card. Cost: a slightly softer preview on high-resolution phones.
- **Ruling 19:** on narrow screens the list picture is a 3:1 strip across the top of the card, not a square at the end. At 360 to 414 px, a date tile, a square and the gaps leave the title less than 6rem, a few letters per line. Cost: cards with a picture are about 6rem taller on phones.
- **Ruling 20:** the list thumbnail's width and height attributes are the small file's real size, not a square. With CSS the aspect-ratio rules decide; without CSS a square would stretch the picture.
- **Ruling 21:** picture addresses change with every replacement, counted in microseconds. Pictures are cached for a year as immutable, so a replacement within the same second would have stayed stale.
- **Ruling 27 (final review):** pictures wider or taller than 3:1 are cropped to 3:1 around the centre at upload. No frame shows more of a wide picture than its centre 3:1, and keeping the full width made a 10000×500 panorama 1600×80. Cost: a very tall picture loses its top and bottom for the Focus choice.
- **Ruling 28 (final review):** uploads up to 20 MB. JPEGs up to 120 megapixels are decoded at 1/2 to 1/8 scale, just above the stored size; PNG and WebP stay at 40 megapixels. 48–50 MP phone photos were refused before. The upload is also processed before the save transaction opens.

## Done when

- Organisers can add, replace, describe, refocus and remove a picture on a session, in German and English. Errors are clear and nothing half-saves.
- Members see the thumbnail in the list, the picture on the session page and in WhatsApp previews. Location data never leaves the server.
- No page except the picture URL reads picture bytes, and the home page's query count is unchanged.
- axe is clean on the changed pages. The view transition looks right in Chromium and is absent with reduced motion.
- The full suite passes, German is complete, and the README says how it works.
