# Plan: round 32, a way to reach the club

Spec: `docs/superpowers/specs/2026-12-16-reach-the-club-design.md` (Rulings 360–377;
§7 binds and amends 363, 364, 366 and 368). Start from the working branch after round 31
is merged. Tests first. Commit after each task. Full suite at the end. Do not touch
`locale/`.

1. **Model, theme, names.** `contact_email` and `links` after `welcome_text`, migration
   `theming/0014_contact`; `theming/links.py` with the name table (§7.9);
   `Theme.contact_email` and `Theme.links` (pairs of name and address) from `theme_from`.
   Tests: defaults, migration order, every table entry, subdomains, `notinstagram.com`,
   `www.`, punycode, a port.
2. **Form and fieldset.** `Meta.fields` (appended), the links widget (`Textarea`, 3 rows),
   `clean_links` (Rulings 361, 376), `clean_contact_email` strips; the Contact fieldset
   (Ruling 377) for editors and viewers; label and help as in spec §2. Tests: validation
   cases with line numbers, place of the fieldset, `fieldsets[1]` is still the cover.
3. **Footer and session line.** `base.html` (Ruling 363 amended) and
   `session_detail.html` (Ruling 364 amended); the one CSS rule. Tests: nothing new
   without the fields; the order with both; every session state; the 404 page; the
   preview copies the saved values (Ruling 375); update the pinned footer string.
4. **Emails.** `Message.reply_to`, the `send_mail` wrapper (§7.1), the foot line in HTML
   and text (§7.2). Tests: `Reply-To` on every kind when set and absent otherwise; both
   lines; the 21 pinned hashes unchanged without a contact email; the nine failure
   patches still fail sending.
5. **Programme.** The line in the QR foot's text (Ruling 368 amended). Tests: present with
   an email, absent without, escaped.
6. **README.** Your club's look (Contact), Privacy page (`PRIVACY_CONTACT` stays separate),
   Extending (`message.reply_to`).
7. **Browser check** (Chromium via `require('playwright')`): the footer with a 40-character
   address and three links at 320, 390 and 1280 px, light and dark; no sideways scroll;
   the session line in the open, full and past states; the programme with the line at the
   most rows of each tier (8, 14 and the tight limit) still prints on one A4 page; axe-core
   on the home and session pages. Report msgids, results and screenshot paths.
