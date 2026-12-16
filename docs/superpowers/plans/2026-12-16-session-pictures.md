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
  - Run them from the repo root (or your worktree's root) as `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest -q -p no:cacheprovider`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Where you work.** Task 1 works in the main checkout `/home/user/reservation` on branch `claude/brave-euler-0s28qv`. Tasks 2 and 3 run in parallel, each in its own git worktree on its own branch made from Task 1's commit (the controller creates them and gives you the path); work, test and commit only there, and never push. Task 4 and Task 5 are done by the controller in the main checkout.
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
- **Staging.** Stage only your own files, by explicit path, and commit with `git commit -F <msgfile> -- <your paths>`. Never `git add -A`, `git add .` or `git commit -a`.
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
- `tests/factories.py` (add `jpeg_bytes(size=(1200, 800), **kw)` and `make_picture(session, **kw)` for the other tasks' tests);
- `tests/test_pictures.py` (new).

- [ ] **Model** exactly as spec section 1. `Focus` as `TextChoices` with labels `_("Top")`, `_("Middle")`, `_("Bottom")`. `verbose_name` `_("picture")`. A property `object_position` returning `"center top"`, `"center"` or `"center bottom"`. `__str__` returns the session's title.
- [ ] **`signups/pictures.py`:**
  - Constants `MAX_UPLOAD_BYTES = 10 * 1024 * 1024`, `MAX_PIXELS = 40_000_000`, `MIN_SIZE = (480, 270)`, `LARGE = 1600`, `SMALL = 640`.
  - `class PictureError(ValueError)` carrying a translated message and a `code` (`too_big_file`, `bad_type`, `too_many_pixels`, `too_small`).
  - `@dataclass(frozen=True) ProcessedPicture(large: bytes, small: bytes, width: int, height: int, small_width: int)`.
  - `process(data: bytes) -> ProcessedPicture`, following spec section 1 steps 1–9 in order. Notes (checked against Pillow 13 by the builder check):
    - Size check on `len(data)` first.
    - Open inside `warnings.catch_warnings(); warnings.simplefilter("ignore", Image.DecompressionBombWarning)` with `Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])`. `UnidentifiedImageError` (a GIF or text lands here) → `bad_type`. `Image.DecompressionBombError` (raised by `open` itself above ~179 MP; it is not an `OSError`) → `too_many_pixels`.
    - Right after `open`, check `im.width * im.height > MAX_PIXELS` → `too_many_pixels`, before anything decodes.
    - Do not add a second format check: phone JPEGs with several pictures open as `"MPO"`.
    - `im.seek(0)` for animated files, then `im.load()`; `OSError` (truncated or corrupt) → `bad_type`; `DecompressionBombError` → `too_many_pixels`.
    - `ImageOps.exif_transpose(im)`; then the minimum-size check.
    - Take `icc = im.info.get("icc_profile")` before any `convert`.
    - Alpha (`RGBA`, `LA`, `PA`, `P` with `transparency`): convert to `RGBA` and paste onto a white RGB background with the alpha as mask.
    - If `icc`: `try: im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB")` `except Exception: pass` (junk profiles must not fail the upload).
    - Then `if im.mode != "RGB": im = im.convert("RGB")` (covers `P`, `L`, `I;16`, `CMYK`).
    - `large = im.copy(); large.thumbnail((1600, 1600), Image.Resampling.LANCZOS)`; `small = large.copy(); small.thumbnail((640, 640), …)`.
    - **Before each save set `.info = {}`**: Pillow's JPEG writer copies `info["comment"]` into the output when no `comment=` is passed. Save with `format="JPEG", quality=…, optimize=True, progressive=True` and no `exif=`, `icc_profile=`, `comment=` arguments.
  - `save_picture(session, processed, *, description="", focus=SessionPicture.Focus.MIDDLE) -> SessionPicture` (update or create, one row per session; `updated_at` changes).
  - `picture_url(public_id, size, updated_at) -> str`: `reverse("session_picture", …) + "?v=" + str(version_of(updated_at))` (import `version_of` from `theming.models`).
- [ ] **View** `session_picture(request, public_id, size)` with `@require_safe`, as spec section 3. URL `s/<str:public_id>/picture/<str:size>.jpg`, name `session_picture`. Use `SessionPicture.objects.filter(session__public_id=public_id).values_list(size, "updated_at").first()` after checking `size in ("small", "large")`. Return `bytes(value)` (PostgreSQL gives a `memoryview`, as in `theming/views.py:brand_logo`).
- [ ] **Test helpers** in `tests/factories.py`: `jpeg_bytes(size=(1200, 800), colour="#2a9d8f", **save_kwargs)` returns an in-memory JPEG; `make_picture(session, size=(1200, 800), **kw)` runs it through `process` and `save_picture` and returns the row.
- [ ] **Tests** (`tests/test_pictures.py`):
  - a 3000×2000 JPEG with GPS EXIF (`ex = Image.Exif(); gps = ex.get_ifd(0x8825); gps[1] = "N"; gps[2] = (47.0, 22.0, 1.0)`; `save(exif=ex, comment=b"secret place")`): both outputs open as JPEG, `getexif()` is empty, `b"Exif"` and `b"secret place"` are not in the bytes, there is no COM segment (`b"\xff\xfe"` marker), and `"exif"`, `"comment"`, `"icc_profile"` are not in `Image.open(out).info`; `large` is 1600×1067, `small` 640×427;
  - orientation 6 (`ex[0x0112] = 6`): a 1200×800 picture comes out `large` 800×1200 (never enlarged), `small` 427×640;
  - a small picture (800×450) is never enlarged: `large` 800×450, `small` 640×360;
  - a transparent PNG becomes white where it was transparent (sample a corner pixel);
  - colour profile: a JPEG tagged with a real profile (`ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()`) calls `ImageCms.profileToProfile` (prove it with `monkeypatch` wrapping the real function); a JPEG with junk `icc_profile` bytes is processed without error; neither output carries `icc_profile`;
  - modes: `P` with transparency, `LA`, `L`, `CMYK` JPEG and a 16-bit PNG all process to RGB JPEGs;
  - errors: 10 MB + 1 byte; a GIF; plain text; a truncated JPEG; 479×300; 9000×5000 (45 MP: a mode `"1"` PNG, about 5 KB); 20000×10000 mode `"1"` PNG (Pillow's own bomb error on `open`); each gives its spec message (English) and `code`;
  - the view: 200 with `image/jpeg`, both sizes; immutable cache with the right `?v=`, `no-cache` without; `nosniff` and CSP headers; 404 for unknown size, unknown session, session without picture; HEAD works; POST is 405;
  - `save_picture` twice keeps one row and replaces the bytes (`version_of` has one-second resolution: compare bytes, and `updated_at` with `>=`); deleting the session deletes the picture.
- [ ] Commit: `feat: sessions can store a picture, made safe and small`.

### Task 2: Pictures on member pages

**Files:** `signups/views.py` (home and session_detail only), `signups/templates/signups/home.html`, `signups/templates/signups/session_detail.html`, `signups/templates/signups/_meta.html`, `signups/static/signups/site.css`, `tests/test_member_pictures.py` (new).

- [ ] **Home query.** Annotate `pic_at=F("picture__updated_at")`, `pic_w=F("picture__small_width")`, `pic_focus=F("picture__focus")` on the existing query (the builder check confirmed the `Sum` stays right and the page stays at 6 queries); verify with a test (two sessions, one with a picture, both with sign-ups: headcounts unchanged). In the view loop set `session.pic_url = picture_url(session.public_id, "small", session.pic_at)` and `session.pic_position` (the focus's `object-position`) when `pic_at`; no template tag.
- [ ] **Home template** (spec section 4): when `session.pic_at`, add `<img class="session-thumb" src="{{ session.pic_url }}" alt="" width="{{ session.pic_w }}" height="{{ session.pic_w }}" loading="lazy" decoding="async" style="object-position:{{ session.pic_position }};view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">` as the last child of the card link (CSS sets the real shape; the attributes only reserve space).
- [ ] **Session page.** In `session_detail`, load `SessionPicture.objects.filter(session=session).defer("large", "small").first()` and pass `picture`, `picture_small_url`, `picture_large_url` (from `picture_url`). Above `<h1>`: `<img class="session-hero{% if state == "cancelled" %} is-cancelled{% endif %}" src="{{ picture_large_url }}" srcset="{{ picture_small_url }} {{ picture.small_width }}w, {{ picture_large_url }} {{ picture.width }}w" sizes="(min-width: 36rem) 34rem, calc(100vw - 2rem)" width height alt="{{ picture.description }}" fetchpriority="high" decoding="async" style="object-position:…;view-transition-name:pic-…;view-transition-class:session-picture">` (the content column is `min(34rem, 100vw - 2rem)`, `--col` in `site.css`).
- [ ] **CSS** (in `site.css`):
  - `.session-thumb` (Ruling 19), mobile first: `order: -1; flex: 1 0 100%; width: 100%; height: auto; aspect-ratio: 3 / 1; object-fit: cover; border-radius: var(--radius);` — a strip across the top of the card (the card already has `flex-wrap: wrap`).
  - From `26rem` (`@media (min-width: 26rem)`; rem media queries follow the browser's text size, so 200 % text keeps the strip): `.session-card:has(.session-thumb) { flex-wrap: nowrap; }`, `.session-card:has(.session-thumb) .session-text { flex-basis: 0; }`, `.session-thumb { order: 0; flex: none; width: 5.5rem; aspect-ratio: 1; margin-inline-start: auto; }`; from `40rem`: `width: 7rem`. Screenshots at 320, 360, 390, 430 and 1280 px, and 390 px with 200 % text: the title column never narrower than about 8rem.
  - `.session-hero`: `display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; border-radius: var(--radius); margin-block: 1rem .25rem;`; `.session-hero.is-cancelled { filter: grayscale(1); }`.
  - In the existing `@media (prefers-reduced-motion: no-preference)` block, indented (an existing test extracts the block up to the first column-0 `}`): `::view-transition-old(*.session-picture), ::view-transition-new(*.session-picture) { width: 100%; height: 100%; object-fit: cover; }`.
  - Print: hide `.session-thumb`; keep the hero.
- [ ] **Link preview.** `_meta.html` accepts optional `image`, `image_width`, `image_height`, `image_alt`. When `image` is given it is used instead of the logo and adds `og:image:width`, `og:image:height`, `og:image:alt` (if not empty) and `<meta name="twitter:card" content="summary_large_image">`. `session_detail.html` passes the absolute **small** URL (`site_url` + `picture_small_url`) with the small file's real width and height (Ruling 18; store or compute the small height: `round(height * small_width / width)` matches Pillow's thumbnail within 1 px — or add `small_height` to the model in Task 1 if you prefer exactness; say which in your report).
- [ ] **Tests** (`tests/test_member_pictures.py`): thumbnail present only for sessions with a picture, `alt=""`, lazy, right URL with version and right focus position; hero with description as alt, `srcset` with real widths, greyscale class when cancelled; no hero on the sent/confirm/manage pages; og tags (absolute URL, sizes, alt, twitter card) with a picture and the logo fallback without; `view-transition-name` values unique per page (parse with `view-transition-name:([^;"]+)`; note `tests/test_design.py:350` parses with `([^"]+)` and must keep passing for pages without pictures, adjust it only if a picture page breaks it and say so); the existing home query-count test still passes; a `CaptureQueriesContext` check that no SQL on home or session page matches `"signups_sessionpicture"\."(large|small)"` (not a bare `small`: `small_width` is selected); hostile description escaped in alt and og:image:alt; site.css size budget.
- [ ] **Browser check.** Screenshots of home and a session page with pictures, light and dark, at 390 px and 1280 px, and at 320 px with 200 % text; the view transition recorded mid-way (Playwright: click a card, screenshot after ~120 ms) to see the thumbnail growing; reduced motion shows none. Use any free port and a scratch DB; stop only the server you started.
- [ ] Commit: `feat: session pictures on the list, the session page and in link previews`.

### Task 3: Picture on the organiser's session form

**Files:** `signups/admin.py` (SessionAdmin only: form, fieldsets, save), `signups/templates/admin/signups/session/change_form.html` (and a new partial if useful), `signups/static/signups/admin-picture.js` (new), `tests/test_admin_pictures.py` (new).

- [ ] **Form.** A `SessionAdminForm(forms.ModelForm)` with `picture_upload` (`forms.FileField(required=False, widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}))`), `picture_description` (`CharField`, max 200, required=False), `picture_focus` (`ChoiceField` from `SessionPicture.Focus`, **required=False**: empty means unchanged, middle for a new picture; existing tests post no focus), `remove_picture` (`BooleanField`, required=False). Labels and help texts as spec section 2. Initial values from the existing picture (load it with `.defer("large", "small")`). `clean_picture_upload` checks `upload.size` against the limit before reading, calls `pictures.process`, turns `PictureError` into a field error and returns the `ProcessedPicture` (or `None`).
- [ ] **Fieldsets.** Replace `fields` with `fieldsets`: the existing fields unchanged in the first (unnamed) fieldset, then `(_("Picture"), {"fields": [...]})`. Hide `remove_picture` when there is no picture (`get_fieldsets` with `obj`). Keep `readonly_fields` working.
- [ ] **Saving.** After the session is saved (`save_model` → `super()` first): new upload → `save_picture(...)`; else remove ticked → delete the row; else if a picture exists and description/focus changed → `SessionPicture.objects.filter(pk=…).update(description=…, focus=…)`, which leaves `updated_at` (and so cached files) alone. The notification logic in `save_related` only looks at `{"starts_at", "place"} & changed_data`; add a test that a picture-only change on a session with confirmed sign-ups sends no mail.
- [ ] **Previews.** On the change page of a session with a picture, show three frames as the member pages crop them, using the `small` URL: the session page's 16:9, the phone list's 3:1 strip and the wide list's square (Ruling 19), each `alt=""` with a visible caption ("On the session page", "In the list on phones", "In the list on larger screens"). Render them through a `readonly_fields` method (`format_html` with URLs and ints only, the picture loaded with `.defer("large", "small")`, never `original.picture` in a template — that loads the bytes), listed first in the Picture fieldset; no `mark_safe` description. `admin-picture.js` changes their `object-position` when the Focus select changes; load it in the change form's `extrahead` only when the session has a picture (pass `has_picture` from `render_change_form`).
- [ ] **Tests** (`tests/test_admin_pictures.py`): upload on the add page creates session + picture; upload on the change page replaces; remove deletes; upload + remove keeps the upload; description/focus update without upload; bad file shows the English message on the field and saves neither the session's other edits nor a picture; no `id_remove_picture` and no preview without a picture (add page and a change page); no mail sent on picture changes; the preview frames and script appear only with a picture; `admin-picture.js` under 1 KB. Use `session_post` from `tests/test_admin.py` for form data.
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
