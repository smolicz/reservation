# Round 56 plan: all my sign-ups

The spec is `docs/superpowers/specs/2026-12-16-my-sign-ups-design.md`. §3 (Rulings
1211–1225) wins over §2 (1201–1209). Work test first, one commit per task, and stage only
your own files by explicit path. No migration.

## Task 1 — the limits and the query (Rulings 1204, 1205, 1211–1213, 1221)

- `ratelimit.allow_key`, with `allow` refactored onto it.
- `signups/mine.py`:
  - `address_key(address)`, the HMAC;
  - `coming_signups(address, now)`, giving the list, at most 31 rows read, so «more» is
    known.
- **Tests:**
  - the refactor keeps `allow`'s behaviour;
  - the HMAC is not the address and is stable;
  - the query includes confirmed, waiting and pending sign-ups;
  - it leaves out cancelled sign-ups, called-off, started, past and example sessions,
    and other addresses;
  - it matches case-insensitively, as stored;
  - the order is by date.

## Task 2 — the email (Rulings 1206, 1207, 1214–1217, 1224, 1225)

- `messages.MY_SIGNUPS` and its three templates, in the page's language with its `lang`.
- Its preheader and "why" line, the 30 cap with the plural line, and the links.
- **Tests:**
  - subject and body in German and English;
  - each entry's title, day and time, place, people and state;
  - the confirm link for a pending sign-up, the manage link otherwise;
  - the waiting number;
  - escaping of a title with `<`;
  - 31 sign-ups give 30 entries and «1 more»;
  - `color-scheme` light;
  - the HTML's `lang`.

## Task 3 — the pages (Rulings 1201–1203, 1216, 1219, 1220, 1222, 1223)

- `MySignupsForm`, the views, the URLs and two templates extending `signups/base.html`.
- The footer link, the privacy sentence and `address.js` on `/my/`.
- Re-pins, named with Ruling 1222: the footer substring, the footer lines, and the nine
  page hashes. Prove each new hash differs from the old page only by the link.
- **Tests:**
  - the GET;
  - CSRF;
  - an invalid address;
  - the same 303 and answer page for known, unknown, past-only, honeypot, device limit and
    address limit;
  - only the known address with sessions to come gets the email;
  - a `NotificationError` still gives the 303 and logs no address;
  - the answer page and the logs hold no address;
  - the footer on every family page;
  - the privacy sentence.

## Task 4 — the browser check and the docs

- **Setup:** your own server on port 8560 with your own SQLite file and `manage.py demo`;
  Chromium at 390 and 1280 px, light and dark, German.
- **What to check:**
  - the footer link;
  - `/my/` with the typo hint (type `name@gmial.com`);
  - send for a demo address that has sign-ups: the answer page, and the email in the
    console or file backend (see settings) with its links working;
  - an unknown address gives the same answer;
  - 44 px targets;
  - no sideways scroll;
  - axe finds nothing.
- README's families section, `docs/test-tour.md`, and spec §4 «Built»: Rulings 1240a,
  1240b, … (only the number 1240 with letters).

## Notes

- English msgids only. Never run `makemessages` or `compilemessages`, and never stage
  `locale/`.
- Run the full suite once at the end, in the background, into a file in the scratchpad,
  and report its last line.
