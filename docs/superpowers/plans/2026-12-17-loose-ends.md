# Plan: round 96, loose ends

Spec: `docs/superpowers/specs/2026-12-17-loose-ends-design.md` (Rulings 5101–5108; §3's
5121–5139 bind over §2; the main session's 5140–5159 bind over both).

**Built after** rounds 88–95 (in the integ checkout) and after the fix waves fixB (4373b–f,
4561g–h) and fix91 (4661a–e), which must be merged first. Rounds 92–94 are specified but not
built. If they are built first, their phone visits go through `VISIT` and get the true width
(5106). None of them touches this round's files except README (92, 93).

**Files other rounds also touch:**
- `tests/test_organisers_pages_tidy.py` (VISIT; every Chromium round);
- `tests/test_a_list_that_is_a_list.py` (fix91 has uncommitted edits);
- `tests/test_heading_style.py` (fixB 4373b);
- `signups/views.py` and `signups/templates/signups/manage.html` (rounds 89 and 90, fix91);
- `signups/static/signups/status.css` and `admin-glance.css` (round 90);
- `theming/templates/admin/theming/appearance/sheet.html` (rounds 86 and 95);
- `signups/templates/signups/session_detail.html` (round 91).

**Before task 1**, re-measure the caps (status.css 2193/2300, admin-glance.css 4644/4700) and the
lines quoted in §2. If a fact has changed, record it as a Ruling 5160a… in §4.

Each task is test-first, one commit per task.

1. **The harness (5106).**
   - Write the guard test, `tests/test_true_width.py`, first: it fails while PHONE,
     HIDE_THE_SCROLLBARS and TRUE_WIDTH exist.
   - Then change VISIT: `PHONES`, two lazy browsers, `overlay`, the clientWidth check, and
     `finally` closing every browser.
   - Pass `"overlay": True` in the a-list visits, and remove PHONE/`on_a_phone`,
     HIDE_THE_SCROLLBARS and TRUE_WIDTH.
   - Run every Chromium file that 5106 names, plus test_notice_band_dark, test_cover_tint,
     test_look_on_one_sheet and test_german_round86. A converted test that fails is a bug: fix
     it here and record it in §4.

2. **Forced colours (5101).** Add the Chromium tests with FORCED_VISIT (session page in each
   state; admin start page and sessions list): Highlight fill, CanvasText outline. Then the
   status.css block, the contexts set, cap 2450; admin-glance's forced block, cap 4800.

3. **A party bigger than the session (5103).** In this order, each with its test first:
   - the form's refusal (`#people-error`, the summary, max 1 and max 7);
   - `change_numbers` for PENDING;
   - the confirm view's FULL redirect (pending and waiting; nothing stored changes), with the
     «full» branches of `confirm_result.html` removed;
   - the manage page: the sentence in both branches, no «Add to calendar», and the `way-on`
     button back at 2+1 on 7;
   - the seven tests listed in 5108;
   - `tests/test_german_round96.py` (xfail) and the README sentence.

   The sentence's msgids go in with translators' comments in forms.py and manage.html.

4. **The sheet's Copy (5104).** Chromium test over the four looks, seven widths, en/de, then the
   one rule.

5. **The comment (5105).** A test that «sticks» is gone from session_detail.html. Then the
   one-line comment, with the page hashes unchanged.

6. **The admin lists (5107).** Tests:
   - filter links ≥ 24 px at 390 and 1280;
   - the total underlined;
   - the sheet linked only on changelists;
   - admin-glance's link after it;
   - cap 300.

   Then `theming/templates/admin/change_list.html` and `theming/static/theming/admin-lists.css`.
   Run axe on the sessions, sign-ups and users lists (light and dark, 320/390/1024/1280). Record
   the 768 px checkbox in §4.

7. **§4.** What the build decided (5160a…). Run the full suite once.
