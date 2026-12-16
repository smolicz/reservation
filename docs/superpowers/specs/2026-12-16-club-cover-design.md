# A cover picture for the club

Round 6. Rounds 1 to 3 gave the club its own colour, font, corners, logo and welcome text. Round 4 gave each session a picture. The home page is the page people share most, but it still opens with a plain white bar and the club's name. Event platforms such as Luma, Eventbrite and Hi.Events open with a wide cover picture. This round lets the club add one cover picture to its look.

## Why

- The organiser asked for clubs to "design their own theme". After colour and logo, a photo of the club is the biggest step, and it needs no design skill.
- Writing on 2026 web design says that "clean and competent" now looks generic. A club's own photo is the most distinctive thing it has.
- The home link is what gets shared in WhatsApp groups. Today its preview shows the logo, or nothing. With a cover, it shows the club.
- Round 4's picture processing already handles the hard parts: phone photos up to 20 MB, removing location data, colour profiles, panoramas.

## Non-goals

- One cover picture: no slideshow and no video.
- No text on the picture (Ruling 30).
- No cover on session pages, which have their own picture. No cover in emails or on the poster (as in Ruling 15).
- No cropping tool. Focus (top, middle, bottom) is enough, as it is for session pictures.

## 1. Storing the cover

- New fields on the `Appearance` row, next to the logo:
  - `cover_large`, `cover_small`: `BinaryField(null=True, editable=False)`;
  - `cover_width`, `cover_height`, `cover_small_width`, `cover_small_height`: `PositiveIntegerField(default=0, editable=False)`;
  - `cover_focus`: `top` / `middle` / `bottom`, default `middle`;
  - `cover_is_sample`: `BooleanField(default=False, editable=False)` (section 5).
- `Appearance.load()` defers `logo`, `cover_large` and `cover_small`. No cached copy and no page except the cover URL reads the bytes. A test captures the SQL of the home page and checks that.
- Processing is `signups.pictures.process`, unchanged. The cover gets the same limits, the same error messages, the same 3:1 crop of panoramas, and the same promise: no metadata survives.
- `Theme` gains `cover: Cover | None`. `Cover` is a small frozen dataclass with `large_url`, `small_url`, `width`, `height`, `small_width`, `small_height` and `position` (the CSS `object-position` of the focus, from `SessionPicture.position_of`). `theme_from` sets it when `cover_width` is non-zero.
- **Ruling 29:** the appearance version counts microseconds, as picture versions do (Ruling 21). Logo, cover and favicon URLs are cached for a year as immutable, so a second save within the same second would have kept the old file. This fixes the logo too. Cost: longer `?v=` numbers.

## 2. The cover URLs

- `/brand/cover/large.jpg?v=…` and `/brand/cover/small.jpg?v=…`, in `theming/urls.py`. They work like the logo view: they read the bytes straight from the database, serve `image/jpeg` with `X-Content-Type-Options: nosniff` and `Content-Security-Policy: default-src 'none'`, and are cached as immutable for a year when `v` matches, `no-cache` otherwise. They return 404 when there is no cover. GET and HEAD only.

## 3. The theme editor

- A new fieldset, "Cover picture", after the logo:
  - `cover_upload`: a file field, `accept="image/jpeg,image/png,image/webp"`, with this help text: "JPEG, PNG or WebP, up to 20 MB. It is shown across the top of the home page. It is made smaller and its location data is removed. Everyone with the link sees it: choose a picture without recognisable children, or ask their parents first.";
  - `cover_focus`: the same three choices as a session picture, with the same help text;
  - `remove_cover`: a checkbox "Remove cover picture", shown only when there is a cover;
  - previews, when there is a cover: "On wide screens" (a 4:1 frame) and "On phones" (a 5:2 frame). The focus select moves both previews, on change and when the page loads, as on the session form. `admin-picture.js` takes its select and frames from data attributes, so both forms use one script.
- As on the session form (round 4, I1), the upload is processed before Django opens the save transaction. An error appears on the field and nothing is saved. Uploading a new cover with `remove_cover` ticked is an error: "Choose a new cover picture or remove it, not both."
- Uploading a cover, or changing its focus, sets `cover_is_sample` to false.
- Organisers who may only view the appearance see the previews, but not the fields.

## 4. The home page

- With a cover, the home page shows a band right under the site header, across the full window width:
  - `<div class="cover"><img src="small" srcset="small 640w, large 1600w" sizes="100vw" width height alt="" fetchpriority="high" decoding="async"></div>`. The `srcset` is left out when the large file is no wider than the small one.
  - The band is `clamp(8rem, 30vw, 20rem)` tall and its height is fixed by CSS, so nothing moves when the picture loads. `object-fit: cover`, with the focus as `object-position`.
  - **Ruling 31:** the cover is decorative (`alt=""`). It sets the mood and carries no information the page needs, just like list thumbnails (Ruling 14). Screen reader users hear the club name and the sessions straight away.
  - In dark mode the picture is shown at 85% brightness, so a bright photo does not glare on a dark page.
  - It is not printed.
- The welcome card (logo and welcome text) moves up 2.5rem into the band, so the band and the card read as one header. On a club without a logo and welcome text, the heading follows the band with normal spacing.
- **Ruling 30:** nothing is written on the picture. Text over a photo needs a dark scrim to stay readable, and with any photo a club might choose, a contrast check cannot prove it is readable. The card below the band carries the words. Cost: a less dramatic look than a headline over the photo.
- The band appears only on the home page. Other pages keep the plain header.

## 5. Sample data

- **Ruling 32:** `manage.py demo` adds a drawn cover (a meadow under a sky with bunting, 1600 × 533, in the soft style of the session pictures) only when the club has no cover. It marks it with `cover_is_sample`. `manage.py demo --remove` removes the cover only while it is still the sample. A club that tries the app sees the cover right away. A club that has uploaded its own cover never loses it. Cost: one more flag on the appearance.

## 6. Link previews

- **Ruling 33:** the home page's `og:image` is the cover's small file (640 px wide, as in Ruling 18), with its width and height and `twitter:card` set to `summary_large_image`. A session without its own picture also uses the cover. A session with a picture keeps its own. The logo is used only when there is no cover. Cost: two sessions without pictures show the same preview picture, but it is the club's.

## 7. Words and documentation

- German: "Titelbild", "Titelbild entfernen", "Auf breiten Bildschirmen", "Auf dem Handy", the help text, and the error. As before: Swiss spelling ("ss"), formal "Sie", no fuzzy entries.
- README: one paragraph under the look and theming section.

## Rulings

- **Ruling 29:** appearance versions count microseconds (section 1).
- **Ruling 30:** no text on the cover (section 4).
- **Ruling 31:** the cover is decorative (section 4).
- **Ruling 32:** the demo adds a sample cover only when the club has none, and removes only its own (section 5).
- **Ruling 33:** link previews fall back to the cover before the logo (section 6).

## Done when

- An organiser can add, refocus, replace and remove a cover, in German and English. Errors are clear and nothing half-saves.
- The home page shows the cover in light and dark mode, on phones and wide screens, without layout shift. Other pages are unchanged.
- No page except the cover URLs reads cover bytes. The home page's query count is unchanged.
- The demo shows a sample cover and removes only that one.
- axe is clean on the home page. The full suite passes, German is complete, and the README describes the cover.
