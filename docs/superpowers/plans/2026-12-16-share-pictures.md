# Round 14: pictures for sharing — plan

Spec: docs/superpowers/specs/2026-12-16-share-pictures-design.md (Rulings
113–123; §8 is binding over earlier sections).

Global constraints for every task:
- Tests first: write the test, see it fail for the right reason, then the
  code. Run the full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German). Tests comparing English text send `HTTP_ACCEPT_LANGUAGE="en"` or
  use `translation.override("en")`; the poster and the share picture are in
  the installation language (`settings.LANGUAGE_CODE`, German by default),
  so tests of their text set `settings.LANGUAGE_CODE = "en"`.
- No "http" text in templates or static files (a test scans them).
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.
- The two tasks run in parallel and must not edit the same files. Task 1
  owns `signups/poster.py` and `poster.html`; Task 2 owns everything else
  listed under it. Another round (map link) may change `signups/admin.py`
  meanwhile; keep Task 2's changes there to `get_urls` and
  `render_change_form`.

## Task 1 — the poster band (Rulings 113, 114, 115; §8.3, §8.10)

Files: `signups/poster.py`, `signups/templates/admin/signups/poster.html`,
a new `tests/test_poster_picture.py`.

1. Context: when the session has a picture and is not cancelled and
   `request.GET.get("picture") != "0"`: `picture` (metadata only, via
   `SessionPicture.objects.defer("large", "small")`), `picture_url`
   (large, versioned, from `signups.pictures.picture_url`) and
   `picture_position` (`SessionPicture.position_of(focus)`); `has_picture`
   tells the toolbar whether a toggle exists at all.
2. Markup after the club bar: `<img class="poster-picture" src alt width
   height style="object-position:…">`; `alt` is the description or "".
   CSS exactly as §8.10.
3. Toolbar: between the back link and the print button, "Print without
   picture" (`href="?picture=0"`) or "Print with picture" (`href="?"`);
   absent when the session has no picture or is cancelled.
4. Tests: band present with the large URL and the position; `?picture=0`
   removes the band and shows "Print with picture"; no picture → no band
   and no toggle; cancelled → none; the queries never load the picture
   bytes (assert with `CaptureQueriesContext` that no query selects the
   `large` column, or count queries); the CSS rule text.

## Task 2 — the share picture (Rulings 116–123; §8.1–8.9, §8.11–8.14)

Files: `signups/qr.py` (`qr_image`), `signups/pictures.py` (a small
read helper, §8.3), a new `signups/share_picture.py` (layout, drawing and
the view), `signups/admin.py` (`get_urls` and `render_change_form`
only), `signups/templates/admin/signups/session/_share.html`,
`signups/static/signups/admin-share.js`, a new
`tests/test_share_picture.py`, `tests/test_poster.py` (only the
parametrised permission tests gain the new URL).

1. `qr_image(data, size)` (§8.6): whole-pixel modules, centred, white;
   test the size, that it scans as the poster's code does (compare the
   module matrix sampled at module centres with `qr_modules`/the code's
   matrix), and white margins.
2. Text helpers (§8.7): `clean_text()` (NFC, drop categories and
   uncovered characters, collapse spaces) and run routing by subset; unit
   tests with "Laternenumzug 🏮 im Park", "Łódź", "über" (becomes
   "über"), a zero-width joiner, a tab.
3. Layout (§8.5): a pure function that returns the boxes and lines for a
   session's texts and the chosen sizes; unit tests for the worst case
   (German, 200-character title, 100-character place, example line):
   bottom ≤ 1030; for a short title the first layout (picture 600, title
   76 px) is chosen.
4. Drawing (§8.1–8.4, §8.8): `share_picture_png(session) -> bytes`. Tests:
   PNG 1080 × 1350; with a session picture, with only a cover, with
   neither (accent block, sample its colour); the tile area's accent
   colour; the QR's dark modules at the bottom right; the plate is the
   card colour; every font choice draws (Standard uses Figtree; check
   through a spy on the font loader or the lru_cache keys); an emoji title
   draws. Look at the PNGs yourself (save a few to the scratchpad and open
   them with the Read tool) and fix what looks wrong: overlaps, cut
   letters, poor contrast.
5. View and URL (§8.11, §8.14): `admin:signups_session_share_picture`,
   headers, 302/403/404; the permission tests in `tests/test_poster.py`.
6. Share panel (§4.3, §8.12): the **Picture** row with the lazy preview
   `<img>`, the hidden `data-share-file` button and the download link with
   `download="<name>"`; not for cancelled sessions. Script per §8.12; a
   test reads the script text for the order (share code before the
   clipboard return), `canShare`, `AbortError`, and no `?.`.
