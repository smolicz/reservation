# Round 54 plan: the look on a phone

The spec is `docs/superpowers/specs/2026-12-16-look-on-a-phone-design.md`. §4 (Rulings
1021–1030) wins over §2 (1001–1013). Work test first, one commit per task, and stage only
your own files by explicit path. No migration and nothing stored.

## Task 1 — the token (Rulings 1002, 1024)

- A small module `theming/look_preview.py`:
  - `LOOK_PREVIEW_HOURS = 48`, `COOKIE = "look_preview"`, `SALT = "theming.look-preview"`;
  - `make_token(code, now=None) -> (token, until)`;
  - `read_token(token, now=None)`, which returns `Preview(code, look, until)` or raises
    `NotAPreview` or `PreviewEnded` (two exception classes);
  - `ends_at(until)`, an aware datetime;
  - `when_words(until)`, the date of Ruling 1028;
  - `preview_link(token)`, `settings.SITE_URL` plus the reversed address.
- **Tests:**
  - a round trip;
  - a changed character means not a preview;
  - another salt means not a preview;
  - a payload of the wrong shape means not a preview;
  - a code this version doesn't read means not a preview;
  - at 47 h 59 min a preview, at 48 h + 1 s ended (patch `timezone.now`);
  - the words in German and English.

## Task 2 — wearing it (Rulings 1004–1006, 1021–1023, 1027)

- `signups.middleware.LookPreview` and its place in `MIDDLEWARE`.
- `theming/context.py` wears the preview off `/admin/`:
  - a copy of `planned(Appearance.load())` with the thirteen values set;
  - `icons_version` the club's;
  - `look_preview` in the context, with `when`;
  - the band's CSS appended to `theme_css`.
- The band in `signups/templates/signups/base.html`, on the `<body>` line.
- **Tests:**
  - the accent in the home page's and a session page's `<style>`;
  - `/admin/` untouched;
  - the cached appearance unchanged;
  - a plan set aside, with the same `icons_version`;
  - an email sent during a preview in the saved look;
  - the headers on a preview's page and not on a normal one;
  - a bad cookie and an ended cookie deleted, the page in the normal look;
  - the band's words, date and link, before the header, and absent without a preview;
  - the pinned family-page hashes still green (`tests/test_card_style.py`,
    `tests/test_motion.py`).

## Task 3 — the families' two addresses (Rulings 1003, 1008, 1030)

- In `theming/views.py`, with the URLs in `theming/urls.py` (`look/end/` first):
  - `look_preview_view`: 303 to home with the cookie, 410 page, or 404;
  - `look_end_view`: 303 to home, deleting the cookie.
- The 410 page extends `signups/base.html` without a preview. It has a heading, the two
  sentences, a link to home, `no-store`, and it removes an old cookie.
- **Tests:**
  - the cookie's flags and `max_age` (`Secure` only on a secure request);
  - the 303's `Location` is always the home page;
  - 410 and 404;
  - `/look/end/`;
  - a token whose characters spell `end` cannot shadow the end address.

## Task 4 — the phone page and the editor's link (Rulings 1010–1012, 1025, 1026)

- `AppearanceAdmin.phone`, its URL and `phone.html`, with QR, words, link, breadcrumbs,
  `no-store` and 400 for a bad code.
- The link in `look_code`'s row. `look-code.js` follows the fields; its cap goes to 3700
  in the same commit.
- **Tests:**
  - anonymous users go to login; a viewer is allowed;
  - the QR is there, with its label;
  - the link uses `SITE_URL`;
  - the date is there;
  - 400 and its sentence;
  - the row's link and its `?code=` for the saved code;
  - no link when there is no code;
  - round 52's row patterns still match;
  - a node fake-DOM test that the link follows a change.

## Task 5 — the browser check and the docs

- Your own server on port 8540 with your own SQLite file and `manage.py demo`. Chromium
  at 390 and 1440 px, light and dark:
  - In the editor, change the colour without saving. The link's `?code=` follows.
  - The phone page shows a QR that decodes to the link. If you can decode it in node,
    do; otherwise compare the link text.
  - Open the link in a second browser context at 390 px. It redirects home in the new
    colour, with the band. A session page wears it too.
  - The first context, which has no cookie, still sees the saved look.
  - «End preview» brings back the saved look.
  - Contrast: axe finds nothing new on home and a session page with the band. The band
    and its link are 44 px.
  - Print the home page with the band (`page.pdf` or the print media type): the band is
    there.
- README's organiser section and `docs/test-tour.md`: a few lines.
- Spec §5 «Built»: Rulings 1040a, 1040b, … (only the number 1040 with letters).

## Notes

- English msgids only. Never run `makemessages` or `compilemessages`, and never stage
  `locale/`.
- Run the full suite once at the end, in the background, into a file in the scratchpad,
  and report its last line.
