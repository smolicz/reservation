# Club Cover Implementation Plan

**Goal:** A club can add one cover picture to its look. The home page shows it as a wide band under the header, and link previews of pages without their own picture show it. The demo adds a sample cover and removes only that one.

**Architecture:**
- **Storage.** New fields on the single `Appearance` row. The bytes are never cached and never read by pages: `load()` and the admin defer them. One method, `Appearance.set_cover`, changes all cover fields together.
- **Processing** reuses `signups.pictures` from round 4, with the upload handling moved to a public `process_upload`.
- **Theme.** `Theme.cover` carries URLs, sizes and the focus position; the two cover URLs serve the bytes.
- **Editor.** The theme editor gets fieldsets, a "Cover picture" fieldset, and processes the upload before the save transaction, like the session form.
- **Member side.** `base.html` gets a `cover` block that only the home page fills. `_meta.html` falls back to the cover before the logo.

**Tech Stack:** Python 3.12, Django 5.2, Pillow (already a dependency), pytest + pytest-django, plain CSS, the existing ES5 admin script.

**Spec:** `docs/superpowers/specs/2026-12-16-club-cover-design.md`. Section 8 ("Builder check amendments") is binding and wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.**
  - Run them from the repo root (or your worktree's root) as `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest -q -p no:cacheprovider`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Where you work.** Each task runs in its own git worktree on its own branch, which the controller creates and names in your prompt. Work, test and commit only there, and never push. Task 4 is done by the controller.
- **TDD.** Write each test first and watch it fail for the right reason before writing the code. Say in your report which tests you saw fail.
- **Budgets.**
  - `signups/static/signups/admin-picture.js` stays under 1024 bytes.
  - `signups/static/signups/site.css` stays under 20 KB and grows by at most 900 bytes in this round. Measure it at the start of your task.
  - No new JavaScript files.
- **Contrast.** Text at least 4.5:1, controls and focus outlines at least 3:1, in light and dark mode.
- **Escaping.** Free text (club name, welcome text) is always escaped. No `mark_safe` on anything containing free text.
- **Translations.** All user-facing text goes through Django translation, except the `manage.py demo` command output, which is English like the rest of that command. Do not edit `locale/`; Task 4 translates.
- **Test language.**
  - `LANGUAGE_CODE` defaults to `"de"`.
  - Tests that assert English text set `settings.LANGUAGE_CODE = "en"`, and requests send `HTTP_ACCEPT_LANGUAGE="en"` (admin tests use the `EN` dict from `tests/test_admin.py`).
- **Existing tests.** Keep them and the text they assert on. Change one only where the spec changes the behaviour it checks; the tests expected to change are listed in each task. Say in your report which you changed and why.
- **Staging.** Stage only your own files, by explicit path, and commit with `git commit -F <msgfile> -- <your paths>`. Never `git add -A`, `git add .` or `git commit -a`.
- **Commits.**
  - The subject starts with `feat:`, `fix:` or `docs:`.
  - The message ends with these two lines:
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
    `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. No page except the two cover URLs reads `logo`, `cover_large` or `cover_small`. That holds with a cold and a warm cache, and on the theme editor's change page.
2. The cover's files, sizes and sample flag always change together. No state gives a cover URL that answers 404 while the home page shows the band.
3. The upload is processed before the save transaction. Errors appear on the field and nothing half-saves. View-only organisers see no upload, focus or remove fields.
4. Home layout: no layout shift, the picture is decorative, dark mode and print work, and every other page is unchanged.
5. The demo never replaces or removes a club's own cover.

---

### Task 1: Storing and serving the cover

**Files:**
- `theming/models.py`, `theming/migrations/0002_*.py` (generated with `makemigrations`; check that `makemigrations --check` is clean afterwards);
- `theming/theme.py`, `theming/views.py`, `theming/urls.py`;
- `signups/pictures.py`, `signups/admin.py` (only the move of `_process_upload`);
- `tests/test_cover.py` (new), `tests/test_theming.py` (two assertions change on purpose).

- [ ] **Model** (spec §1, §8.7, §8.14):
  - `Appearance.CoverFocus(TextChoices)`: `TOP = "top"`, `MIDDLE = "middle"`, `BOTTOM = "bottom"`, labelled like `SessionPicture`'s focus choices ("Top", "Middle", "Bottom").
  - Fields: `cover_large`, `cover_small` (`BinaryField(null=True, editable=False)`); `cover_width`, `cover_height`, `cover_small_width`, `cover_small_height` (`PositiveIntegerField(default=0, editable=False)`); `cover_focus` (`CharField(max_length=10, choices=CoverFocus, default=MIDDLE)`); `cover_is_sample` (`BooleanField(default=False, editable=False)`).
  - A module constant `BLOB_FIELDS = ("logo", "cover_large", "cover_small")`.
  - `set_cover(self, processed, *, sample=False)`: with a `ProcessedPicture`, set both files, the four sizes from it, and `cover_is_sample = sample`. With `None`, set both files to `None`, the sizes to 0 and `cover_is_sample` to `False`. It does not save and does not touch `cover_focus`. Type the argument loosely, or import `ProcessedPicture` under `TYPE_CHECKING` only: `theming` must not import `signups` at run time.
- [ ] **`load()`** (spec §8.1): `cls.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]`, then cached as before. There is no second query.
- [ ] **Versions** (spec §8.8): `version_of(updated_at)` returns `int(updated_at.timestamp()) * 1_000_000 + updated_at.microsecond` (0 when empty). `signups.pictures.picture_version` returns `str(version_of(updated_at))` and keeps its name and callers. In `tests/test_theming.py`, the expected favicon `?v=` values at lines 89–90 and 184 become `version_of(...)`. Those are the only existing tests that change.
- [ ] **`process_upload`** (spec §8.5): move `signups/admin.py`'s `_process_upload` to `signups/pictures.py` as `process_upload(upload) -> ProcessedPicture | PictureError`, with the same behaviour (size check first, then `process`). The session admin imports it. Keep its tests green; no new behaviour.
- [ ] **Theme** (spec §1, §8.14):
  - `@dataclass(frozen=True) class Cover`: `large_url`, `small_url`, `width`, `height`, `small_width`, `small_height`, `position`.
  - `COVER_POSITIONS = {"top": "center top", "middle": "center", "bottom": "center bottom"}`. Copy the strings `SessionPicture.position_of` uses; a test checks that the two agree for every choice.
  - `Theme.cover: Cover | None = None`, the last field.
  - `theme_from` sets it when `cover_width` is non-zero. The URLs are `/brand/cover/large.jpg?v={version}` and `/brand/cover/small.jpg?v={version}`, built with `reverse` like the logo if the logo uses it, otherwise as literals matching `theming/urls.py`.
- [ ] **Cover URLs** (spec §2, §8.15): two literal paths in `theming/urls.py`, `brand/cover/large.jpg` and `brand/cover/small.jpg`, both pointing to one `@require_safe` view with the size as a keyword argument.
  - The view reads `values_list(f"cover_{size}", "cover_width", "updated_at")` for `pk=1` and answers 404 when there is no row, no bytes, or a zero width.
  - Headers are as in `brand_logo`, with `image/jpeg`: immutable for a year when `v` equals `str(version_of(updated_at))`, `no-cache` otherwise, `nosniff`, `Content-Security-Policy: default-src 'none'`.
- [ ] **Tests** (`tests/test_cover.py`, English; make pictures with the helpers in `tests/test_pictures.py` or `tests/factories.py`):
  - `set_cover` with a picture sets all six fields and the flag. With `None` it clears all of them, including the flag.
  - Saving `Appearance.load()`'s copy keeps the cover bytes and sizes.
  - Home page SQL, cold cache (call `cache.clear()` first) and warm: no captured query selects `logo`, `cover_large` or `cover_small`. Use `CaptureQueriesContext` and check each SQL string's selected columns.
  - Two saves within the same second give two different versions: patch `timezone.now` or set `updated_at` by hand.
  - `Theme.cover` is `None` without a cover. With one it has the right URLs (containing the version), sizes and position for each focus.
  - `COVER_POSITIONS` agrees with `SessionPicture.position_of` for top, middle and bottom.
  - Cover URLs: 200 with `image/jpeg` and the stored bytes, and immutable for the right `v`. `no-cache` for a stale or missing `v`. HEAD gives 200 without a body. 404 without a cover and after `set_cover(None)`. POST gives 405. Each query selects only its own blob (capture the SQL).
- [ ] Commit: `feat: the club's cover picture is stored and served`.

### Task 2: The cover in the theme editor

Runs in its own worktree after Task 1 is merged. It can run in parallel with Task 3.

**Files:** `theming/forms.py`, `theming/admin.py`, `theming/templates/admin/theming/appearance/change_form.html`, `signups/static/signups/admin-picture.js`, `tests/test_cover_admin.py` (new).

- [ ] **Form** (spec §3, §8.2, §8.5):
  - `cover_upload`: `FileField(required=False)`, labelled "Cover picture", with `accept="image/jpeg,image/png,image/webp"` and the spec §3 help text.
  - `cover_focus`: `ChoiceField(required=False)`, labelled "Focus", with `Appearance.CoverFocus.choices` and the same help text as the session picture's focus. The initial value is the stored focus. Empty means unchanged.
  - `remove_cover`: `BooleanField(required=False)`, labelled "Remove cover picture".
  - `clean_cover_upload()` returns `getattr(upload, "processed", None) or process_upload(upload)`. A `PictureError` becomes a `ValidationError(str(err), code=err.code)`.
  - `clean()` adds "Choose a new cover picture or remove it, not both." to `cover_upload` when both a valid upload and `remove_cover` are present. It adds nothing when the upload already has an error.
  - `save()` (or `AppearanceAdmin.save_model`, whichever the logo already uses):
    - a valid upload: `set_cover(processed)`, focus applied if given;
    - `remove_cover`: `set_cover(None)`;
    - otherwise a changed, non-empty focus: set `cover_focus` and `cover_is_sample = False`.
    - An upload also sets `cover_is_sample = False`, which `set_cover` already does.
- [ ] **Admin** (spec §8.3, §8.5, §8.6, §8.12):
  - `get_queryset` returns `super().get_queryset(request).defer(*BLOB_FIELDS)`.
  - `get_fields` becomes `get_fieldsets`:
    - With change permission: the existing fields in their current order (logo fields included) as the first fieldset, then a fieldset "Cover picture" with `cover_previews` (only when `cover_width`), `cover_upload`, `cover_focus`, `remove_cover` (only when `cover_width`).
    - Without change permission: the first fieldset without `logo_upload` and `remove_logo`, and the cover fieldset with `cover_previews` only, and only when there is a cover.
    - Keep `current_logo` where it is today.
  - `cover_previews`: a read-only field that renders two frames, labelled "On wide screens" (aspect ratio 4.5 / 1, width 20rem) and "On phones" (2.9 / 1, width 11rem). Each frame shows the small file with `alt=""` and the focus as `object-position`. Then a link "Open the home page" (`target="_blank"`, `rel="noopener"`).
    - Frame styles follow `signups/templates/admin/signups/session/change_form.html` lines 9–13 (`.cover-frame`, `.cover-frame img`, `.cover-frame-wide`, `.cover-frame-phone`).
    - Build the HTML with `format_html`.
  - `changeform_view(request, object_id=None, ...)`: when `request.method == "POST"`, `request.FILES.get("cover_upload")` exists and `self.has_change_permission(request)` is true, set `upload.processed = process_upload(upload)` before `super()`, as `SessionAdmin.changeform_view` does.
- [ ] **Template:** `theming/templates/admin/theming/appearance/change_form.html` includes `admin-picture.js` only when the appearance has a cover, with `data-focus="id_cover_focus" data-frames=".cover-frame img"`, and adds the frame styles.
- [ ] **Script** (spec §8.13): `admin-picture.js` reads `document.currentScript.dataset.focus` (default `"id_picture_focus"`) and `.frames` (default `".picture-frame img"`). Read `currentScript` at the top level, before any function runs. Keep `focus.addEventListener("change", show);` and the `show();` line, ES5 `var`, under 1024 bytes. The session form keeps working without data attributes.
- [ ] **Tests** (`tests/test_cover_admin.py`, English, admin client as in `tests/test_appearance_admin.py`):
  - Upload: a JPEG with GPS EXIF makes a cover with sizes; the stored bytes carry no EXIF; the home page then shows the band (assert only that `/brand/cover/` appears; Task 3 builds the band, so in this worktree check `Appearance` and `current_theme().cover` instead if the home page does not show it yet).
  - Errors: a non-picture file, one over 20 MB (use the oversize trick from `tests/test_admin_pictures.py`), and a too-small picture each give the German or English message on the field. Nothing changes: the cover, the accent and the club name are all as before.
  - Upload plus remove: the "not both" error, and nothing changes.
  - Remove clears everything, including the flag.
  - Focus change alone keeps the bytes and clears `cover_is_sample`.
  - An existing `form_data()`-style post without any cover field still saves (302), and the cover is unchanged.
  - The upload is processed before the save transaction: copy `test_the_picture_is_processed_before_the_save_transaction_opens` from `tests/test_admin_pictures.py` with `transaction=True`.
  - A view-only organiser (permission looked up with `content_type__app_label="theming"`) sees the previews, but no `cover_upload`, `cover_focus`, `remove_cover`, `logo_upload` or `remove_logo` inputs. An upload POST by that organiser is not processed.
  - The change page's SQL selects no blob column.
  - The script is under 1024 bytes and still matches the existing script tests. The appearance page includes it with the data attributes only when there is a cover.
- [ ] **Existing tests that change on purpose:** none expected. If a test in `tests/test_appearance_admin.py` relied on `get_fields`, adapt it and say why.
- [ ] Commit: `feat: organisers add a cover picture in the theme editor`.

### Task 3: The cover on the home page, in link previews and in the demo

Runs in its own worktree after Task 1 is merged, and after round 5's member-pages task is merged, because both change `home.html` and `site.css`. It can run in parallel with Task 2.

**Files:** `signups/templates/signups/base.html`, `home.html`, `_meta.html`, `signups/static/signups/site.css`, `signups/demo_pictures.py`, `signups/demo.py`, `signups/management/commands/demo.py`, `tests/test_cover_home.py` (new), `tests/test_demo.py` (additions).

- [ ] **Band** (spec §4, §8.11):
  - `base.html`: `{% block cover %}{% endblock %}` between `</header>` and `<main>`.
  - `home.html` fills it when `theme.cover` exists: `<div class="cover"><img src="{{ theme.cover.small_url }}"` with a `srcset` of `small 640w, large 1600w` only when `theme.cover.width > theme.cover.small_width`, `sizes="100vw"`, `width`/`height` of the large file, `alt=""`, `fetchpriority="high"`, `decoding="async"`, and `style="object-position: {{ theme.cover.position }}"`.
  - The welcome section gets the extra class `welcome-over-cover` when there is a cover.
- [ ] **CSS** (spec §8.11), in the file's one-line style:
  - `.cover { height: clamp(8rem, 30vw, 20rem); overflow: hidden; background: var(--border); }`
  - `.cover img { display: block; width: 100%; height: 100%; object-fit: cover; }`
  - `.welcome-over-cover { position: relative; margin-top: -3rem; }`
  - The welcome card keeps its own card background and shadow. Check that it is fully opaque in both modes.
  - In the dark-mode media query: `.cover img { filter: brightness(.85); }`.
  - In print: `.cover` hidden, `.welcome-over-cover { margin-top: 0; }`.
- [ ] **Link previews** (spec §6, §8.10): in `_meta.html`, an `{% elif theme.cover %}` branch before the logo branch. It writes `og:image` (`{{ site_url }}{{ theme.cover.small_url }}`), `og:image:width`/`height` (the small file's), and `twitter:card` = `summary_large_image`, with no `og:image:alt`.
- [ ] **Demo drawing** (spec §5, §8.4): `draw_cover() -> bytes` in `signups/demo_pictures.py`. It draws a 1600 × 600 meadow under a sky with a string of bunting, in the soft colours of the session scenes, and returns PNG or JPEG bytes. It is not added to `SCENES`. Parametrise the existing helpers' size, or give the cover its own small helpers; do not change any session scene's output.
- [ ] **Demo** (spec §8.9):
  - `create_examples`, inside its transaction: read `Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]`. When its `cover_width == 0`, call `set_cover(process(draw_cover()), sample=True)` and `save()`.
  - `remove_examples()` keeps returning the number of sessions. In the same transaction, when the row has `cover_is_sample`, `set_cover(None)` and `save()`. Report whether it did, either through a second function or a small result the command can read; do not change the `int` return.
  - The command prints "Removed the sample cover picture." when it removed one. That line is in English, like the rest of the command.
- [ ] **Tests** (`tests/test_cover_home.py` and `tests/test_demo.py`, English):
  - The home page with a cover:
    - the band comes before `<main>`, with `alt=""`, the srcset rule both ways, the focus position and `fetchpriority`;
    - the welcome card has `welcome-over-cover` with a logo or welcome text;
    - with neither, no welcome card and no stray class.
  - Without a cover: no band, and no `welcome-over-cover`.
  - The session page and the member's page never show the band.
  - `og:image` on home is the cover's small URL, absolute, with its size and `summary_large_image`.
  - A session with its own picture keeps its picture.
  - A session without a picture uses the cover.
  - With a cover and a logo, the cover wins. Without a cover, the logo branch is as before.
  - CSS: the rules above exist (use the `css_rule` helper in `tests/test_design.py`), including the print and dark ones. site.css is within budget.
  - Demo:
    - `create_examples` on an empty club adds a sample cover of 1600 × 600 (large) with `cover_is_sample`.
    - On a club with its own cover, it keeps that cover's bytes and the flag stays false.
    - `remove_examples` removes the sample cover, and keeps a club's own cover.
    - The command prints the extra line only when it removed one.
    - A second `--remove` changes nothing.
    - The session-picture tests in `tests/test_demo.py` stay as they are.
  - Check `tests/test_german_round2.py` (it calls `create_examples` and reads the home page) still passes.
- [ ] Commit: `feat: the cover picture on the home page, in link previews and in the demo`.

### Task 4: German, README

Done by the controller after Tasks 2 and 3 are merged.

**Files:** `locale/de/LC_MESSAGES/django.po` / `.mo`, `README.md`, `tests/test_german_round6.py` (new).

- [ ] `makemessages` with the project's usual flags. Translate every new msgid in Swiss German ("ss", formal "Sie"): "Titelbild", "Titelbild entfernen", "Auf breiten Bildschirmen", "Auf dem Handy", "Startseite öffnen", the help text and the error. Then `msgcat --width=79` and `compilemessages`. No fuzzy, no untranslated, no ß.
- [ ] README: a cover paragraph next to the logo bullet in the look and theming section. The "Try it" section mentions the sample cover and that `demo --remove` removes it.
- [ ] German tests: the theme editor's cover fieldset (labels, help text, frame captions, link), the "not both" error, and a picture error on the cover field.
- [ ] Commit: `feat: German for the club cover; docs`.
