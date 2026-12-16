# Plan: round 26, the right address

Spec: `docs/superpowers/specs/2026-12-16-right-address-design.md` (Rulings 265–278 and §8).
Tests first for each task. Commit after each task. Run the full suite at the end:
`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.

1. **The over state (277–278).**
   - Tests: an ended session shows the notice and the home link, with no `cal-link`, no
     capacity bar and no form. A started but unended session keeps the closed notice
     and the calendar link. A cancelled session shows the home link.
   - Code: `_session_state`, and `session_detail.html` lines 12, 16 and 18–22.
2. **Map link line (274).**
   - Rewrite `tests/test_map_link.py:171-174` to the new markup and add a test that
     there is no " · " before the link.
   - Change `_session_facts.html` and add the CSS (`display:block`,
     `min-block-size:1.5rem`, on a new selector).
3. **People in words (275).**
   - Rewrite `tests/test_design.py:121-123` and `tests/test_waiting_member_pages.py:99`.
   - New tests: one-sided counts, the 0-and-0 fallback, and the name on its own line on
     the manage page.
   - Change `confirm_result.html` (both blocks) and `manage.html` (both blocks), using
     the exact existing plural msgids.
4. **Typo hint (265–269).**
   - `address.js`: a pure `suggest(address)` with the export guard, and the hint UI.
   - `forms.py`: `aria-describedby` and the `data-` attribute on the email widget.
   - `session_detail.html`: the help text gets `id="email-help"`, plus the empty
     `mail-hint` paragraph with its permanent `role="status"` span, and the script tag
     after the steppers tag.
   - CSS for `.mail-hint` and its link-style button, with a 24 px target.
   - Tests: a pytest that runs the typo table through `node` (skipped without node), and
     template tests for the attribute, the ids and the script tag (open and full only).
5. **Sent page and correcting (270–272).**
   - Store on submit. Clear the entry when the page shows form errors.
   - On the sent page: `{% load static %}`, the `data-` public id, the sent-to line
     (filled with textContent) and the fix link to `#fix-address`.
   - On `#fix-address`: fill the fields, dispatch input events, focus and select the
     address, then `history.replaceState`.
   - Tests for the sent-page markup and the script tag.
6. **Privacy (273).** A new `<p>` and a test. Check `tests/test_previews_privacy.py`.
7. **CSS cap.** Raise the `site.css` cap in each test that holds it by the least step of
   500 that fits.
8. **New msgids.** List them in the report; the German is done on the working branch.
   Do not touch `locale/`.
9. **Manual browser check** with the machine's Chromium (Playwright is available via
   `require('playwright')` from any directory):
   - the hint appears for `anna@gmial.com` on blur, and pressing it fixes the field;
   - send, then the sent page shows the address, and the fix link refills the form with
     the − and + states right;
   - the over page;
   - axe (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`)
     at 390 px light and dark with the hint showing.

   Report the results. Run a server only on a free port with a scratch database, and
   stop it by PID.
