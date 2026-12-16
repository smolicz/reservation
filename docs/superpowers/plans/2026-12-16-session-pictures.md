# Session Pictures Implementation Plan

**Goal:** One optional picture per session. Organisers upload it on the session form. Members see a thumbnail in the list and a wide picture on the session page, and WhatsApp shows it in link previews. Location data never leaves the server.

**Architecture:**
- **Storage.** A `SessionPicture` row per session (one-to-one, its own table) holds two JPEG renditions as bytes plus their sizes, focus and description.
- **Processing.** `signups/pictures.py` uses Pillow to check, turn upright, convert to sRGB, shrink and re-encode an upload. Re-encoding drops all metadata.
- **Serving.** `signups/views.py:session_picture` serves one rendition, cached like the logo.
- **Member pages** read picture facts through annotations or a deferred query, never the bytes.
- **Organiser form.** Extra form fields on `SessionAdmin`'s form and a "Picture" fieldset, plus a tiny focus-preview script.

**Tech Stack:** Python 3.12, Django 5.2, Pillow, pytest + pytest-django, plain CSS and vanilla JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-16-session-pictures-design.md`. Its **(call)** lines are binding.

## Global Constraints

- **Running tests.**
  - Run them from the repo root as `. .venv/bin/activate && DEBUG=1 pytest -q`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Dependencies.** Only Pillow (Task 1). Nothing else.
- **Nothing loads from another server.** No page, stylesheet or script loads anything from another server.
- **Picture bytes.** No page reads `SessionPicture.large` or `.small` except the picture view, and the demo/processing code that writes them. Use annotations, `.values()`, `.only()` or `.defer()`.
- **JavaScript.**
  - Optional and only enhancing; every page and form works without it.
  - No inline `<script>` in templates. No new script on member pages.
  - `signups/static/signups/admin-picture.js`: under 1 KB.
  - `signups/static/signups/site.css`: under 20 KB and at most 1 KB larger than before this round (12 333 bytes at the start).
- **Contrast.**
  - Text: at least 4.5:1. Controls and focus outlines: at least 3:1.
  - This applies in light and dark mode, the organiser area's dark theme included.
  - Organiser-area UI uses Django admin's CSS variables.
- **Escaping.** Free text (titles, descriptions, club name) is always escaped. No `mark_safe` on anything containing free text.
- **Translations.**
  - All user-facing text goes through Django translation.
  - Do not edit `locale/`; the last task translates.
- **Test language.**
  - `LANGUAGE_CODE` defaults to `"de"`.
  - Tests that assert English text set `settings.LANGUAGE_CODE = "en"`, and admin requests send the `EN` header the existing admin tests use (`HTTP_ACCEPT_LANGUAGE="en"`).
- **Test pictures** are made in memory with Pillow (`Image.new`, `ImageDraw`), never committed as binary files.
- **Existing tests.** Keep them and the text they assert on. Change one only where the spec changes the behaviour it checks, and say so in your report.
- **Staging.** Stage only your own files, by explicit path. Never `git add -A`, `git add .` or `git commit -a`: other agents work in the same checkout.
- **Commits.**
  - The subject starts with `feat:`, `fix:` or `docs:`.
  - The message ends with these two lines:
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
    `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. Location and other metadata never survive processing; orientation and colour profile are handled; every error path gives the spec's message and saves nothing.
2. No page except the picture URL selects picture bytes; the home page's query count is unchanged.
3. Caching and headers of the picture URL match the logo's.
4. The organiser form: replace/remove/describe/refocus work on add and change pages; a picture change never emails members; errors keep the whole form unsaved.
5. Member pages: thumbnail decorative, hero described, `srcset`/`sizes` honest, view-transition names unique per page and only under reduced-motion: no-preference, og:image absolute.

---

### Task 1: Storing and serving pictures

**Files:**
- `pyproject.toml` (add `"pillow>=11"` to `dependencies`); install it into `.venv` with `.venv/bin/pip install -e .`;
- `signups/models.py` (add `SessionPicture`), `signups/migrations/0003_sessionpicture.py` (generated with `makemigrations`);
- `signups/pictures.py` (new);
- `signups/views.py` (add `session_picture`), `signups/urls.py`;
- `tests/test_pictures.py` (new).

- [ ] **Model** exactly as spec section 1. `Focus` as `TextChoices` with labels `_("Top")`, `_("Middle")`, `_("Bottom")`. `verbose_name` `_("picture")`. A property `object_position` returning `"center top"`, `"center"` or `"center bottom"`.
- [ ] **`signups/pictures.py`:**
  - Constants `MAX_UPLOAD_BYTES = 10 * 1024 * 1024`, `MAX_PIXELS = 40_000_000`, `MIN_SIZE = (480, 270)`, `LARGE = 1600`, `SMALL = 640`.
  - `class PictureError(ValueError)` carrying a translated message and a `code` (`too_big_file`, `bad_type`, `too_many_pixels`, `too_small`).
  - `@dataclass(frozen=True) ProcessedPicture(large: bytes, small: bytes, width: int, height: int, small_width: int)`.
  - `process(data: bytes) -> ProcessedPicture`, following spec section 1 steps 1–9 in order. Notes:
    - Open with `Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])`; `UnidentifiedImageError` → `bad_type`.
    - Check `im.width * im.height > MAX_PIXELS` **before** `im.load()`. Also catch `Image.DecompressionBombError` / `DecompressionBombWarning` raised as error → `too_many_pixels`.
    - Truncated or corrupt data raising `OSError` on load → `bad_type`.
    - `im.seek(0)` for animated files.
    - Colour profile: if `im.info.get("icc_profile")`, convert with `ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB")`; any exception → keep the picture unconverted.
    - Alpha (`RGBA`, `LA`, `P` with transparency): paste onto a white RGB background using the alpha as mask.
    - `thumbnail((n, n), Image.Resampling.LANCZOS)` on copies; save with `format="JPEG", quality=…, optimize=True, progressive=True` and **no** `exif=`, `icc_profile=` or `comment=` arguments.
  - `save_picture(session, processed, *, description="", focus=SessionPicture.Focus.MIDDLE) -> SessionPicture` (update or create, one row per session).
  - `picture_url(public_id, size, updated_at) -> str`: `reverse("session_picture", …) + "?v=" + str(version_of(updated_at))` (import `version_of` from `theming.models`).
- [ ] **View** `session_picture(request, public_id, size)` with `@require_safe`, as spec section 3. URL `s/<str:public_id>/picture/<str:size>.jpg`, name `session_picture`. Use `SessionPicture.objects.filter(session__public_id=public_id).values_list(size, "updated_at").first()` after checking `size in ("small", "large")`.
- [ ] **Tests** (`tests/test_pictures.py`):
  - a 3000×2000 JPEG with GPS EXIF (build it with `Image.Exif()`, tag 0x8825 GPSInfo with latitude) and a `comment`: both outputs open as JPEG, `getexif()` is empty, the raw bytes contain neither `b"Exif"` nor `b"GPS"` nor the comment; `large` is 1600×1067, `small` 640×427;
  - orientation 6 (rotated): a 1200×800 picture tagged orientation 6 comes out 800×1200 scaled into 1067×1600;
  - a small picture (800×450) is never enlarged: `large` 800×450, `small` 640×360;
  - a transparent PNG becomes white where it was transparent (sample a corner pixel);
  - a picture with a Display P3-like ICC profile (build one with `ImageCms.createProfile("sRGB")` tagged on a JPEG is enough to exercise the path) comes out without `icc_profile` in `Image.open(out).info`;
  - errors: 10 MB + 1 byte; a GIF; plain text; a truncated JPEG; 479×300; 9000×5000 (45 MP, made cheaply as a 1-bit PNG or by patching the header); each gives its spec message (English) and `code`;
  - the view: 200 with `image/jpeg`, both sizes; immutable cache with the right `?v=`, `no-cache` without; `nosniff` and CSP headers; 404 for unknown size, unknown session, session without picture; HEAD works; POST is 405;
  - `save_picture` twice keeps one row and updates `updated_at`; deleting the session deletes the picture.
- [ ] Commit: `feat: sessions can store a picture, made safe and small`.

### Task 2: Pictures on member pages

**Files:** `signups/views.py` (home and session_detail only), `signups/templates/signups/home.html`, `signups/templates/signups/session_detail.html`, `signups/templates/signups/_meta.html`, `signups/static/signups/site.css`, `tests/test_member_pictures.py` (new).

- [ ] **Home query.** Annotate `pic_at=F("picture__updated_at")`, `pic_w=F("picture__small_width")`, `pic_width=F("picture__width")`, `pic_height=F("picture__height")`, `pic_focus=F("picture__focus")` on the existing query. Make sure the `Sum` annotation stays correct with the extra join: the picture join is one-to-one, so it adds no rows, but verify with a test (two sessions, one with a picture, both with sign-ups: headcounts unchanged).
- [ ] **Home template** (spec section 4): when `session.pic_at`, add `<img class="session-thumb" src="{{ small url }}" alt="" width=… height=… loading="lazy" decoding="async" style="object-position:…;view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">` as the last child of the card link. Width/height attributes are the small rendition's size; compute the small height in the view or with `widthratio`. A template tag or a tiny helper in `pictures.py` is fine; keep the template readable.
- [ ] **Session page.** In `session_detail`, load `SessionPicture.objects.filter(session=session).defer("large", "small").first()` and pass it as `picture`. Above `<h1>`: `<img class="session-hero{% if cancelled %} is-cancelled{% endif %}" src=large srcset="small {small_width}w, large {width}w" sizes="(min-width: 46rem) 44rem, calc(100vw - 2rem)" width height alt="{{ picture.description }}" fetchpriority="high" decoding="async" style="object-position:…;view-transition-name:pic-…;view-transition-class:session-picture">`. Check the actual content width in `site.css` and make `sizes` match it.
- [ ] **CSS** (in `site.css`):
  - `.session-thumb`: `flex: none; width: 5.5rem; aspect-ratio: 1; height: auto; object-fit: cover; border-radius: var(--radius); margin-inline-start: auto;` and 7rem from 40rem up. It must not wrap under the text on a 320 px screen with 200 % text, unless the text column would get narrower than about 8rem; check with a screenshot.
  - `.session-hero`: `display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; border-radius: var(--radius); margin-block: 1rem .25rem;`; `.session-hero.is-cancelled { filter: grayscale(1); }`.
  - In the existing `@media (prefers-reduced-motion: no-preference)` block: `::view-transition-old(*.session-picture), ::view-transition-new(*.session-picture) { width: 100%; height: 100%; object-fit: cover; }`.
  - Print: hide `.session-thumb`; keep the hero.
- [ ] **Link preview.** `_meta.html` accepts optional `image`, `image_width`, `image_height`, `image_alt`. When `image` is given it is used instead of the logo and adds `og:image:width`, `og:image:height`, `og:image:alt` (if not empty) and `<meta name="twitter:card" content="summary_large_image">`. `session_detail.html` passes the absolute large URL (`site_url` + `picture_url(...)`).
- [ ] **Tests** (`tests/test_member_pictures.py`): thumbnail present only for sessions with a picture, `alt=""`, lazy, right URL with version and right focus position; hero with description as alt, `srcset` with real widths, greyscale class when cancelled; no hero on the sent/confirm/manage pages; og tags (absolute URL, sizes, alt, twitter card) with a picture and the logo fallback without; `view-transition-name` values unique per page (parse all names on home and on a session page); the existing home query-count test still passes; a `CaptureQueriesContext` check that no SQL on home or session page selects the `"large"` or `"small"` column (check the quoted column names in the SQL); hostile description escaped in alt and og:image:alt; site.css size budget.
- [ ] **Browser check.** Screenshots of home and a session page with pictures, light and dark, at 390 px and 1280 px, and at 320 px with 200 % text; the view transition recorded mid-way (Playwright: click a card, screenshot after ~120 ms) to see the thumbnail growing; reduced motion shows none. Use any free port and a scratch DB; stop only the server you started.
- [ ] Commit: `feat: session pictures on the list, the session page and in link previews`.

### Task 3: Picture on the organiser's session form

**Files:** `signups/admin.py` (SessionAdmin only: form, fieldsets, save), `signups/templates/admin/signups/session/change_form.html` (and a new partial if useful), `signups/static/signups/admin-picture.js` (new), `tests/test_admin_pictures.py` (new).

- [ ] **Form.** A `SessionAdminForm(forms.ModelForm)` with `picture_upload` (`forms.FileField`, widget `ClearableFileInput`→ plain `FileInput` with `accept="image/jpeg,image/png,image/webp"`), `picture_description` (`CharField`, max 200, required=False), `picture_focus` (`ChoiceField` from `SessionPicture.Focus`, initial middle), `remove_picture` (`BooleanField`, required=False). Labels and help texts as spec section 2. Initial values from the existing picture (load it with `.defer("large", "small")`). `clean_picture_upload` reads the upload (checking `upload.size` against the limit before reading), calls `pictures.process` and turns `PictureError` into a field error; keep the `ProcessedPicture` in `cleaned_data`.
- [ ] **Fieldsets.** Replace `fields` with `fieldsets`: the existing fields unchanged in the first (unnamed) fieldset, then `(_("Picture"), {"fields": [...]})`. Hide `remove_picture` when there is no picture (`get_fieldsets` with `obj`). Keep `readonly_fields` working.
- [ ] **Saving.** After the session is saved (`save_model` → `super()` first): new upload → `save_picture(...)`; else remove ticked → delete the row; else if a picture exists and description/focus changed → update them. Make sure the "session changed" notification logic (see how `save_model` / `services` detect time and place changes) ignores all picture fields; add a test that uploading a picture to a session with confirmed sign-ups sends no mail.
- [ ] **Previews.** On the change page of a session with a picture, show both frames (wide 16:9 and square) as the member pages crop them, using the `small` URL, inside the Picture fieldset (e.g. via the fieldset's description or a template block: choose the least intrusive way that keeps the fieldset's markup valid), each `alt=""` with a visible caption "On the session page" / "In the list". `admin-picture.js` changes their `object-position` when the Focus select changes. Load the script only when the picture exists.
- [ ] **Tests** (`tests/test_admin_pictures.py`): upload on the add page creates session + picture; upload on the change page replaces; remove deletes; upload + remove keeps the upload; description/focus update without upload; bad file shows the English message on the field and saves neither the session's other edits nor a picture; no "remove" box without a picture; no mail sent on picture changes; the preview frames and script appear only with a picture; `admin-picture.js` under 1 KB. Use `session_post` from `tests/test_admin.py` for form data.
- [ ] **Browser check.** Screenshots of the Picture section with and without a picture, light and dark admin theme, 1280 px and 390 px; axe on the add and change pages (no new findings; the known one is Django's empty first column heading in the sign-up table).
- [ ] Commit: `feat: organisers add a picture to a session`.

### Task 4: Drawn pictures for the sample sessions

**Files:** `signups/demo_pictures.py` (new), `signups/demo.py`, `tests/test_demo.py` (add tests; do not change existing assertions).

- [ ] `draw(kind: str, size=(1600, 900)) -> bytes` returns a PNG drawn with `ImageDraw`: flat shapes, soft colours, no text. Kinds: `gym` (coloured balls on a floor), `forest` (layered hills and triangle trees, a sun), `lanterns` (deep-blue night, glowing circles with a soft halo), `playground` (sun, hills, a simple swing frame), `market` (bunting triangles on a line). Keep it to about 80 lines; it should look calm and pleasant, not busy. Deterministic (no randomness, or a fixed seed).
- [ ] `create_examples` passes each drawing through `pictures.process` and `save_picture` (description empty: the drawings are decorative). Match drawings to the five examples by a key stored alongside the example definitions, not by translated title.
- [ ] **Tests:** after `create_examples`, all five sessions have a picture with JPEG bytes and sizes 1600×900 / 640×360; `demo --remove` leaves no `SessionPicture` rows; drawing is deterministic (same bytes twice).
- [ ] **Browser check.** Look at all five drawings on the home page and one session page; adjust colours/shapes until they look calm and intentional at 390 px and 1280 px.
- [ ] Commit: `feat: sample sessions come with drawn pictures`.

### Task 5: German and README

**Files:** `locale/de/LC_MESSAGES/django.po` / `.mo`, `README.md`, `tests/test_german_round4.py` (new).

- [ ] `makemessages` (the project's usual flags), translate every new msgid in Swiss German ("ss", formal "Sie"), `msgcat --width=79`, `compilemessages`; no fuzzy, no untranslated.
- [ ] README paragraph per spec section 6.
- [ ] German tests: the Picture fieldset labels/help, the error messages, the focus choices, the previews' captions.
- [ ] Commit: `feat: German for session pictures; docs`.
