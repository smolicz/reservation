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
  - previews, when there is a cover: "On wide screens" (a 4.5:1 frame) and "On phones" (a 2.9:1 frame). The focus select moves both previews, on change and when the page loads, as on the session form. `admin-picture.js` takes its select and frames from data attributes, so both forms use one script.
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

- **Ruling 32:** `manage.py demo` adds a drawn cover (a meadow under a sky with bunting, 1600 × 600, in the soft style of the session pictures) only when the club has no cover. It marks it with `cover_is_sample`. `manage.py demo --remove` removes the cover only while it is still the sample. A club that tries the app sees the cover right away. A club that has uploaded its own cover never loses it. Cost: one more flag on the appearance.

## 6. Link previews

- **Ruling 33:** the home page's `og:image` is the cover's small file (640 px wide, as in Ruling 18), with its width and height and `twitter:card` set to `summary_large_image`. A session without its own picture also uses the cover. A session with a picture keeps its own. The logo is used only when there is no cover. Cost: two sessions without pictures show the same preview picture, but it is the club's.

## 7. Words and documentation

- German: "Titelbild", "Titelbild entfernen", "Auf breiten Bildschirmen", "Auf dem Handy", the help text, and the error. As before: Swiss spelling ("ss"), formal "Sie", no fuzzy entries.
- README: one paragraph under the look and theming section.

## 8. Builder check amendments (binding)

The builder check (report in the round's ledger) found these. Where they differ from the sections above, this section wins.

1. **Cold cache.** `Appearance.load()` creates and reads the row with `defer("logo", "cover_large", "cover_small")` in one `get_or_create`; the full `SELECT` before it goes. This also fixes the logo, whose bytes were read once a minute per worker. The SQL test checks a cold and a warm cache.
2. **Focus field.** `cover_focus` is a form field `ChoiceField(required=False)` with the current value as initial, not a model-derived field. Empty means unchanged. Existing admin posts that do not send it keep working.
3. **Fieldsets.** `AppearanceAdmin.get_fields` becomes `get_fieldsets`. With change permission: the existing fields, then "Cover picture" with `cover_previews` (only with a cover), `cover_upload`, `cover_focus`, `remove_cover` (only with a cover). Without change permission: no upload, focus or remove fields at all, for the logo too: the current logo and the cover previews only. A view-only test checks it.
4. **Demo drawing.** A separate `draw_cover()` in `signups/demo_pictures.py` draws a 1600 × 600 scene (8:3, inside the 3:1 limit, so `process` keeps it whole). It is not one of the session `SCENES`, so the tests counting session pictures are unaffected.
5. **Processing before the transaction.** `signups.admin._process_upload` moves to `signups/pictures.py` as `process_upload(upload)` (returns a `ProcessedPicture` or a `PictureError`); both admins use it. `AppearanceAdmin.changeform_view` processes `cover_upload` before calling `super()` when the user may change the appearance, and sets `upload.processed`, as the session admin does. `clean_cover_upload` in `theming/forms.py` uses `getattr(upload, "processed", None) or process_upload(upload)`. The "new cover and remove" check sits in `clean()` and is skipped when the upload already has an error.
6. **No bytes in the admin.** `AppearanceAdmin.get_queryset` defers `logo`, `cover_large` and `cover_small`. A test checks that the change page selects none of them.
7. **One method changes the cover.** `Appearance.set_cover(processed: ProcessedPicture | None, *, sample=False)` sets both files, the four sizes and `cover_is_sample` together, or clears all of them (`None`). The form and the demo both use it, then `save()`. `theme_from` decides on `cover_width != 0`.
8. **Versions.** `theming.models.version_of(updated_at)` becomes `int(ts) * 1_000_000 + microsecond`, and `signups.pictures.picture_version` returns `str(version_of(...))`, so there is one definition. `tests/test_theming.py` lines 89–90 and 184 change on purpose. Any appearance save gives the cover a new address, so browsers fetch it again: accepted, saves are rare.
9. **Demo.** `create_examples` adds the sample cover inside its transaction, only when `cover_width == 0`, through `set_cover(..., sample=True)` and `save()` on a row read with the blobs deferred (never the cached copy, never `update()`). `remove_examples()` keeps returning the number of sessions; it clears the cover only while `cover_is_sample`. The command prints one more line when it removed the sample cover: "Removed the sample cover picture."
10. **Link previews.** The cover branch goes in `_meta.html` before the logo branch, so every page without a picture of its own uses the cover: home, the session pages without a picture, privacy, confirmation and the member's page. It sets `og:image` (absolute, the small file), its width and height, and `twitter:card` = `summary_large_image`; no `og:image:alt`.
11. **Layout.**
    - `base.html` gets `{% block cover %}{% endblock %}` between the site header and `<main>`; only `home.html` fills it.
    - `.cover { height: clamp(8rem, 30vw, 20rem); overflow: hidden; background: var(--border) }`, `.cover img { display: block; width: 100%; height: 100%; object-fit: cover }`. The image gets the focus as an inline `object-position`. It has no `view-transition-name`.
    - With a cover, the welcome card gets the extra class `welcome-over-cover`: `position: relative; margin-top: -3rem` (2.5rem into the band, after main's .5rem top padding). Without a welcome card nothing moves.
    - Print hides `.cover` and resets the card's margin.
    - Dark mode: `@media (prefers-color-scheme: dark) { .cover img { filter: brightness(.85) } }`.
12. **Editor previews.** The two frames show what visitors see at typical widths: "On wide screens" at 4.5:1 (a 1440 px window) and "On phones" at 2.9:1 (a 375 px phone). Next to them, a link "Open the home page" (new tab).
13. **Script.** `admin-picture.js` reads the select id and the frames selector from `document.currentScript.dataset` (`data-focus`, `data-frames`), defaulting to `id_picture_focus` and `.picture-frame img`, so the session form needs no change. It keeps its `addEventListener("change", show)` and `show();` shape and stays under 1024 bytes. The theme editor includes it only when there is a cover.
14. **Focus positions.** `Appearance.CoverFocus` is its own `TextChoices` (top, middle, bottom); `theming/theme.py` keeps a three-entry position map. A test checks it agrees with `SessionPicture.position_of` for every choice. `theming` does not import `signups`.
15. **Cover URLs.** Two literal paths, `brand/cover/large.jpg` and `brand/cover/small.jpg`. Each selects only its own blob, `cover_width` and `updated_at`; 404 when there is no cover. Tests cover the immutable response, the `no-cache` response for a stale `v`, HEAD, and 404 after removal.
16. **German.** Every new string: the fieldset title, the field labels, the help text, both frame captions, "Open the home page", and the error. The demo command's new line stays English, like the rest of that command's output. Recompile and commit the `.mo`. A `tests/test_german_round6.py` checks the German page strings.
17. **Known gaps, accepted.**
    - The theme editor's live previews show a session page, not the home page, so they do not show the band (Ruling 34).
    - On windows wider than 1600 px the large file is enlarged (up to 1.6 times at 2560 px). A sharper file would double the stored size for few visitors.
    - After a cover is removed, another worker may show the band for up to 60 seconds (the appearance cache), as with the logo today.

## Rulings

- **Ruling 29:** appearance versions count microseconds (section 1).
- **Ruling 30:** no text on the cover (section 4).
- **Ruling 31:** the cover is decorative (section 4).
- **Ruling 32:** the demo adds a sample cover only when the club has none, and removes only its own (section 5).
- **Ruling 33:** link previews fall back to the cover before the logo (section 6).
- **Ruling 34:** no home-page preview in the theme editor this round. The cover fieldset shows the band in two frames, plus a link to the home page. A live home preview would need sample sessions and a new preview view. Cost: the band is seen in context only on the real home page.

## Done when

- An organiser can add, refocus, replace and remove a cover, in German and English. Errors are clear and nothing half-saves.
- The home page shows the cover in light and dark mode, on phones and wide screens, without layout shift. Other pages are unchanged.
- No page except the cover URLs reads cover bytes. The home page's query count is unchanged.
- The demo shows a sample cover and removes only that one.
- axe is clean on the home page. The full suite passes, German is complete, and the README describes the cover.
