# Round 96: loose ends («Lose Enden»)

Date: 2026-12-17. Rulings 5101–5119; builder check 5121–5139 (§3); main session 5140–5159;
built 5160a… (§4); review 5161a… (§5); fixed 5162a… (§6).

## 1. Why

Earlier rounds put seven things off: the capacity bar in forced colours (4541), «Zuletzt
bearbeitet» (4542), the confirmation link of a party bigger than the session (4461g's note), the
sheet's Copy button (round 86), a stale template comment (round 91), tests that say 320 px but lay
out at 305 px (4372f), and the admin lists' targets. This round closes them. Each one was checked
against the integ checkout (d0446d0, rounds 88–95) and measured in Chromium on port 8752, on a copy
of r15check migrated through theming 0036. Two need no change (4542 and the Save buttons). The rest
are small. No migration, no look field, no new JavaScript, and site.css is not touched.

| Item | Found | Ruling |
|---|---|---|
| Capacity bar, forced colours | The families' `.bar` has no edge there (site.css draws it with an inset shadow, which forced colours drop) and its fill becomes Canvas, so the bar disappears. The admin's `.cu-bar`/`.fs-bar` keep their border, but the fill is Canvas, so a full bar looks empty. | 5101 |
| «Zuletzt bearbeitet» | Measured on the start page (German). At 390 px it comes last, at y 1820 of 1955, below «Demnächst», which already lists the next five sessions with their fill. At 1280 px it sits in the right column (260×123) beside «Erste Schritte». | 5102: kept |
| Too-big party's link | Still a bug. A pending party of 4+4 on a session of 7 with 3 places left follows its link and gets «This session is full». Its page says «Not confirmed yet. Please open the confirmation link…», which sends it round in a circle. A party too big for the places left but within the maximum already lands on «You are on the waiting list». | 5103 |
| Sheet's Copy | The glow's «Copy» stands inline after «RGB … 208», which stretches that line (German, 600 px; English at several widths). | 5104 |
| Comment «sticks» | Wrong since 4606: the bar is `position: fixed`. | 5105 |
| 320 px tests | `VISIT` keeps Chromium's 15 px classic scrollbars, so 320 lays out at 305. Three files already work around this in three different ways. | 5106 |
| Admin lists | Filter links are 20 px high («Anzahl anzeigen» 17). axe target-size fails on the sessions list (8), the sign-ups list (14–32) and the users list (9) at every width. The «N gesamt» link in the search line has no underline and 1.01:1 against its grey text. The Save buttons pass for nine colours, light and dark: text ≥ 4.91:1, edge ≥ 4.52:1, 35 px high. | 5107 |

## 2. Rulings

- **5101 — The capacity bar in forced colours.** Forced colours keep author system colours, so
  the bars use them.
  - **Families.** At the end of `signups/static/signups/status.css`:
    ```css
    /* Forced colours (Ruling 5101): the bar keeps an edge and its fill in the system's own colours. */
    @media (forced-colors: active) {
      .bar { outline: 1px solid CanvasText; }
      .bar[class]::before { background: Highlight; }
    }
    ```
    `[class]` makes the fill selector as specific as `.bar.is-few::before`, and coming last it
    wins. The bar keeps its words («3 von 7 Plätzen belegt»), so the meaning never rests on the
    colour. Size: 2193 + 226 bytes. The cap in `test_status_chips.py` goes from 2300 to 2450
    (naming this ruling). `test_the_tokens_are_set_as_site_css_sets_its_own` gains
    `("@media (forced-colors: active)",)` in its set of contexts.
  - **Admin.** `signups/static/signups/admin-glance.css`'s existing
    `@media (forced-colors:active)` block gains
    `.cu-bar[class] span,.first-steps .fs-bar[class] span{background:Highlight}` (74 bytes).
    `[class]` is there to beat `.cu-bar.gl-few span` and index.html's inline
    `.first-steps .fs-bar span`, which comes later. The borders stay; forced colours draw them
    in CanvasText. The cap in `test_lists_that_fit.py` goes from 4700 to 4800.
  - **Measured.** Injected last, light and dark: every bar (room, few, full; «Demnächst»;
    «Erste Schritte»; the sessions list) shows its edge and a Highlight fill as long as its share.
    The builder confirms that the cascade holds with the rules in their real place.
  - **Tests.** Chromium with `FORCED_VISIT` (test_button_style), on a session page with each
    state and on the admin start page and sessions list (rendered with admin_client and served
    as test_organisers_pages_tidy serves them). Each fill's computed `background-color` must
    equal a probe element's `Highlight`. The families' bar's `outline-color` must equal
    CanvasText, with width 1 px.

- **5102 — «Zuletzt bearbeitet» stays; 4542 is closed.** «Demnächst» (round 90) is already the
  "next sessions with their fill" that the box would become. A second list would repeat it. The
  box is the organiser's way back to what they edited last, and Ruling 895 has already made it
  readable. On a phone it is the last thing on the page, and on a laptop it fills a column that
  would otherwise be empty. No change. INDEX_BEFORE stays as pinned.

- **5103 — A party bigger than the whole session.** The 4461 sentence («Not confirmed yet.
  Please open the confirmation link…») is the cause of the circle. The 4561a sentence («…When
  you confirm, you are put on the waiting list.») is false for this party, because a party
  bigger than the session never waits (`places_left_if_waiting` returns None). So the landing
  page says what is true and offers the one way on, which is fewer people.
  - **The sign-up form refuses it.** `SignupForm` keeps its `session`. Its `clean()` raises
    `ValidationError(too_many(max_people), code=NO_PEOPLE)` when adults + children is more than
    a set `max_people`. The error shows where «Please enter at least one person.» shows: in
    `#people-error` under the numbers and in the error summary, and errors.js clears it when a
    number is typed. `too_many` is a module-level `ngettext` with literal msgids (not inside an
    f-string), with a `# Translators:` comment. The preview (`session=None`) does not check.
  - **No growing past it.** `services.change_numbers` refuses a PENDING party that grows past
    the maximum (NotEnoughPlaces, as 4461g already does for WAITING).
  - **The confirmation link lands on the sign-up's page.** In `views.confirm`, after
    `confirm_signup(…, waiting_list=True)`: `if outcome == FULL: return redirect(manage_path)`.
    With `waiting_list=True`, FULL means `too_big` and nothing else, and it changes nothing
    stored. That also covers a party left bigger than the session after the organiser lowered
    the maximum, both pending and waiting. The «full» branch of `confirm_result.html` and its
    `<title>` branch can no longer be reached, so they are removed. Every other outcome renders
    byte for byte as before. The «This session is full» msgid becomes obsolete (the main session's
    .po).
  - **The page says it.** The manage view gets
    `too_big = editable and status in (pending, waiting) and services.too_big(session, party_size)`.
    - In the pending branch, `{% elif too_big %}` before `{% elif not confirm_here %}` shows
      the sentence in place of «Not confirmed yet…».
    - In the waiting branch, the sentence follows the number.
    - «Add to calendar» is not shown for it (`and not too_big`): it has no place and cannot get one.
    - The numbers form, «Personenzahl ändern», is the way on. Once the party fits the session,
      round 89's `<form class="way-on">` button comes back (tested: 2+1 on 7).
  - **Words.** `This session has %(max)s place in all. Please enter at most %(max)s person.` /
    `This session has %(max)s places in all. Please enter at most %(max)s people.` (one msgid
    pair, used by ngettext in forms.py and by `{% blocktranslate count max=session.max_people %}`
    in manage.html). German: «Dieser Anlass hat insgesamt %(max)s Platz. Bitte geben Sie höchstens
    %(max)s Person an.» / «Dieser Anlass hat insgesamt %(max)s Plätze. Bitte geben Sie höchstens
    %(max)s Personen an.» `tests/test_german_round96.py`, marked xfail, holds both forms at
    max 1 and max 7.
  - **The confirmation email is unchanged** (Ruling 5161a). The form now stops such a party before any email is sent. A party
    made too big later by a lowered maximum has its link land on its page (above). Its email
    never promised the waiting list, because `would_wait` is False for it.
  - **README.** After the waiting-list paragraph: «A party larger than the whole session cannot
    sign up: the form says how many places the session has. If the maximum is lowered below a
    party that has signed up, its confirmation link opens its page, which says the same and
    lets it change the numbers.»
  - **Prototype.** In a scratch copy, 101 test files that touch `max_people`, `confirm_url`,
    `manage_url` or the session page gave 4798 passed and 9 failed. Two of the failures are
    test_heading_style tests that already fail on integ (fixB's 4373b). The other seven are the
    tests listed in §2's last item. A second run used the FULL redirect with the «full» branches
    removed, over a probe test and test_moment_of_joy, test_saved_titles_links,
    test_waiting_member_pages and test_waiting_list_says_so: 189 passed, with the same seven
    failures. The pinned confirmed, waiting and closed pages are unchanged.

- **5104 — The sheet's Copy under its code.** In `theming/templates/admin/theming/appearance/sheet.html`,
  after `.sub { margin-top: .5mm; }`:
  `.sub .copy { display: block; }`. The sheet's `[hidden] { display: none !important; }` still
  hides the button where there is no clipboard, and print still hides it. Measured every 8 px
  from 320 to 1280, in English and German (glow): the button sits at the left of the dd, 2 px
  under the code, 44 px high, with no stretched line and no sideways scroll. This applies to
  every `.sub` (glow, tinted, second header, outlined); the main swatches' Copy keeps its cell.
  **Test:** `SHEET_VISIT` for those four looks at 320, 360, 390, 600, 768, 1024 and 1280, in en
  and de. For each visible `.sub .copy`:
  - its top is at or below its code's bottom;
  - its left is the dd's left (±1 px);
  - its height is ≥ 44;
  - the code's box is under 24 px high;
  - `scrollWidth ≤ clientWidth`.

- **5105 — The comment says «fixed».** session_detail.html line 34's comment becomes, on the
  same single line: `{# The sign-up bar: open or full, never in the preview (Rulings 627, 722); on
  narrow screens it is fixed at the screen's foot while the form is still below (Rulings 4606,
  4661b). Its dot keeps with what follows (Rulings 2930, 2952f). #}`. A `{# #}` comment renders
  nothing, so every page hash holds. The tests that read the template's source
  (test_a_list_that_is_a_list, test_session_picture_colours' newline count, test_status_where_you_decide,
  test_the_session_page) do not quote the comment. One test asserts that «sticks» is gone from
  the source.

- **5106 — One harness, and a phone's width is the true width.** This replaces 4372f's «left
  as they were». The task suggested a `true_width(page)` helper that injects
  `::-webkit-scrollbar{display:none}`. That is not chosen: it changes the page under test (a
  stylesheet the site never sends, which would also hide a scroll strip's bar that a test
  checks). Instead, phone visits launch Chromium as a phone shows it, with scrollbars that take
  no width. That is Playwright's default `chromium.launch()`, which the sheet and the previews'
  harness already use.
  - **In `tests/test_organisers_pages_tidy.py`.**
    - `PHONES = 430`, moved here from test_heading_style, which imports it.
    - `VISIT` launches at most two browsers, lazily: the default launch for a visit with
      `overlay`, and the classic launch (`ignoreDefaultArgs: ["--hide-scrollbars"]`, which
      Ruling 3152g keeps on purpose at desktop widths) for the rest.
      `const overlay = visit.overlay ?? visit.width <= PHONES;`. A visit may set
      `"overlay": true` above 430 (the a-list tests' 600 and 1024).
    - After `goto`, an overlay visit throws unless
      `document.documentElement.clientWidth === visit.width`, so no test can claim a width it
      does not lay out at.
    - Every browser is closed in `finally`.
    - The anchors that other scripts are built from stay as they are:
      `const page = await context.newPage();` (FORCED_VISIT),
      `{ viewport: { width: visit.width, height: 900 } }` (PLAYED, SCHEMED_VISIT, test_cover_tint),
      and the `seen.push(…)` line (PLAYED).
  - **Removed.** test_a_list_that_is_a_list's `PHONE` script and `on_a_phone`; its visits pass
    `"overlay": True` (Ruling 4660d's purpose is unchanged). test_heading_style's
    `HIDE_THE_SCROLLBARS`. test_own_font's `TRUE_WIDTH`.
  - **Guard test** (`tests/test_true_width.py`):
    - `--hide-scrollbars` appears only in tidy's VISIT;
    - no test file contains `webkit-scrollbar{display:none}` (with any spacing);
    - every script built from VISIT differs from it, so each anchor was found;
    - on a page taller than the window, a visit at 320 measures `clientWidth` 320 and one at
      1280 measures 1265, which is the desktop's classic scrollbar, kept.
  - **Tests that now lay out at their true width.**
    - test_organisers_pages_tidy: the wide logo.
    - test_small_things: the month fade at 390 and 320, the name error at 390, the address hint
      at 390.
    - test_the_session_page: the focus summary, the bar out of view, a failed sign-up landing,
      the other dates in en/de at 320/360/390, the club name at 320, tabbing onto the bar.
    - test_a_list_that_is_a_list: the compact row, long words, no band.
    - test_button_style: the four styles and the forced bar.
    - test_status_where_you_decide: the phone visit of
      `test_from_60rem_the_open_page_shows_one_chip_and_the_full_page_keeps_its_one`.
    - test_tips_for_your_page:
      `test_a_field_a_tip_leads_to_lands_with_its_label_in_view`.
    - test_heading_style and test_own_font, through the harness.

    The sheet's and the previews' harnesses (test_look_on_one_sheet, test_previews_follow_the_form,
    test_header_second, test_look_mix, test_session_picture_colours) already lay out at the true
    width.
  - **Prototype.** In a scratch copy, all of these passed (928 + 445 tests) once the a-list
    visits passed `"overlay": True`. No converted test found a bug. If one fails after fixB and
    fix91 are merged, that is a real bug, and it is fixed in this round (§4).

- **5107 — The admin lists: 24 px filter links, an underlined total.**
  - **Template.** A new `theming/templates/admin/change_list.html`:
    `{% extends "admin/change_list.html" %}{% load static %}{% block extrastyle %}{{ block.super }}<link rel="stylesheet" href="{% static 'theming/admin-lists.css' %}">{% endblock %}`.
    It extends the template of the same name recursively, which Django supports, and theming
    comes before `django.contrib.admin`. Every changelist gets the sheet, including users and
    groups. The sessions and sign-ups overrides extend it, and their admin-glance link follows it.
  - **Sheet.** A new `theming/static/theming/admin-lists.css` (258 bytes, cap 300, pinned in
    the test):
    ```css
    /* Django's lists (Ruling 5107): a filter link 24 px high (WCAG 2.5.8); the «N total» link underlined in its grey line (1.4.1). */
    #changelist-filter a{display:flex;align-items:center;min-height:24px}
    #changelist-search .quiet a{text-decoration:underline}
    ```
  - **Measured.** axe finds no violations at 320, 390, 1024 and 1280, light and dark, on the
    sessions, sign-ups and users lists, filtered and searched.
  - **Left as is.** The Save buttons pass and stay. One axe finding is left on purpose: at
    exactly 768 px, a row checkbox in the sign-ups list sits 9.9 px under a header sort link,
    because the table is squeezed beside the filter. That is Django's own layout at one width,
    and it is recorded, not fixed.
  - **Tests.** Every filter link's box is ≥ 24 px high at 390 and 1280 (Chromium). The total
    link computes `text-decoration-line: underline`. The admin pages that are not changelists
    do not link the sheet. The admin-glance link still comes last on the sessions and sign-ups
    lists.

- **5108 — What does not change, and how the tests prove it.**
  - No members' page changes its bytes. 5101 and 5104 change only sheets and the admin sheet
    page. 5105 changes a comment. 5103 changes output only for a party bigger than its session.
    The page-hash helpers (`before_round_81` and the rest) and test_moment_of_joy's pinned
    outcomes (confirmed, waiting, closed) hold unchanged.
  - The admin start page and every page that is not a changelist are as pinned (INDEX_BEFORE,
    base_site's inline style).
  - No look field, migration, look code or JavaScript file.
  - **Existing tests that change with 5103.** In each, the outcome is now the sign-up's page or
    the refused form:
    - test_waiting_member_pages `test_party_bigger_than_the_session_is_not_put_on_the_list`
      (302 to `/m/…`, still not on the list);
    - test_saved_titles_links `…confirm_page_title…[full]` (the parameter goes);
    - test_moment_of_joy `OUTCOMES["full"]` and its two `[full]` parameters, and
      `test_a_full_session_does_not_celebrate` (it becomes «the link of a party bigger than the
      session lands on its page, and nothing celebrates»);
    - test_waiting_list_says_so `test_the_form_adds_the_partys_size_when_it_would_wait[4-0-3-2-]`
      (that case now asserts the refusal) and
      `test_a_party_bigger_than_the_whole_session_is_promised_nothing` (the sentence in place of
      NOT_YET).

## 3. Builder check (Rulings 5121–5139) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Measured on tar copies of integ at 953080c (fixB, fix91, round 95; rounds 92–94 not built) with
Django 5.2.20, Playwright 1.63.0, Chromium 158.0.8127.88 and axe-core 4.14.1. bc96/work holds
5106, bc96/w103 holds 5103, and bc96/wo holds 5101, 5104, 5105 and 5107. The dev server ran on 8754
against r15check migrated through theming 0036 (bc96/db.sqlite3). These rulings bind over §2
wherever they differ.

**5121 — The facts, re-measured.** The draft's base is wrong. It says d0446d0, but I measured
953080c. During this check integ moved to eef1f93 (round 95's review fixes). That commit adds
WOFF2 tests to test_own_font, one more own_font Chromium test (on the previews' live-server
harness, which 5106 does not touch) and one msgid. It touches none of round 96's files.

These hold as drafted:
- status.css is 2193 B (cap 2300, test_status_chips.py:56).
- admin-glance.css is 4644 B (cap 4700, test_lists_that_fit.py:771).
- The «sticks» comment is session_detail.html line 34.
- sheet.html: line 17 is `[hidden]{display:none !important}`, line 129 is `.sub { margin-top: .5mm; }`, and line 198 hides `.copy` in print.
- site.css is not touched.

The draft is wrong or incomplete on these points:
- the reason for the flag (5122);
- one a-list test and own_font's wide visits (5124);
- an eighth 5103 test and two obsolete msgids (5130);
- the waiting page's false promise (5128);
- which looks have `.sub`, and how a test can see a Copy button at all (5133);
- the filter's eye icon, the 768 px finding and the link order (5135).

**5122 — 5106: use the flag `--hide-scrollbars`. It lays the page out at the stated width.**
When headless, Playwright 1.63 adds `--hide-scrollbars` (coreBundle.js:43341).

I measured a 3000 px page with an `overflow-x:auto` strip.
- Default launch: `innerWidth` = `clientWidth` = 320, 390, 430, 600, 1280. The strip's bar is 0 px.
- Classic launch (`ignoreDefaultArgs: ["--hide-scrollbars"]`): `clientWidth` is the width − 15, and the strip's bar is 15 px.
- Media queries follow the full width in both.

So the flag acts like a phone: the page lays out at its width, and scrollbars take no room, as a
phone's overlay bars do. The draft rejects the page style because it would also hide a strip's
bar, but the flag does the same, so that reason does not hold. The real reasons are these:
- The style can only be injected after load. The page loads and its scripts run at 305 first (month.js measures `scrollWidth − clientWidth`; signup-bar.js starts an IntersectionObserver). The test then depends on their observers firing again before it measures.
- It puts a stylesheet the site never sends into the page under test.

A headed run drops the flag. The check in 5123 then throws, which is right.

**5123 — 5106: the change goes in tidy's VISIT only.** Built and run in bc96/work:
- `PHONES = 430` above VISIT, which becomes `VISIT = FIND_CHROMIUM + f"const PHONES = {PHONES};" + r"""…`. test_heading_style imports PHONES from tidy.
- `const browsers = {}; const browserFor = async (overlay) => (browsers[overlay] ??= await chromium.launch(overlay ? {} : { ignoreDefaultArgs: ["--hide-scrollbars"] }));`
- For each visit: `const overlay = visit.overlay ?? visit.width <= PHONES;` then `const browser = await browserFor(overlay);`.
- After `goto`, an overlay visit throws unless `document.documentElement.clientWidth === visit.width`, with url, width and the measured width in the message. All 1138 visits logged on integ opened HTML pages, so the check always has a document.
- `finally { for (const browser of Object.values(browsers)) await browser.close(); }`
- The three anchors stay byte for byte: `const page = await context.newPage();`, `{ viewport: { width: visit.width, height: 900 } }` and the `seen.push(await page.evaluate(…))` line. FORCED_VISIT, SCHEMED_VISIT and PLAYED still build and pass.
- The comment above VISIT says this: phones up to 430 px get no scrollbars, and wider visits get a desktop's 15 px bars.

**5124 — 5106: every harness, and which visits change.**

The Chromium harnesses in tests/:
1. tidy's VISIT and `in_chromium`.
2. Built from VISIT by replacing a string: a-list `PHONE`, button_style `FORCED_VISIT`, notice_band_dark `SCHEMED_VISIT` (also used by test_cover_tint) and the_session_page `PLAYED`.
3. Their own scripts: look_on_one_sheet `SHEET_VISIT` (also used by german_round86) and previews `IN_CHROMIUM` (the live server at 1024; also used by header_second, look_mix, session_picture_colours and own_font's newest test). Both already use the default launch.
4. Measure wrappers: heading_style `HIDE_THE_SCROLLBARS` (at 430 and below) and own_font `TRUE_WIDTH` (at every width).

Everything outside group 3 goes through VISIT, so this one change reaches every phone visit.

A logging copy of VISIT, run over the 17 Chromium files, found the visits at 430 px or less that laid out narrower than stated:
- a-list: the compact row, long words, no band, and fix91's `test_on_a_phone_the_bar_stays_hidden_once_the_form_has_gone_past`. The draft misses the last one.
- button_style: the four styles at 390, and the forced bar.
- heading_style: both phone tests.
- own_font: 320, and the editor's sample at 320.
- tidy: the wide logo.
- small_things: the month fade (320 and 390), the name error, the address hint.
- status_where_you_decide: the 390 visit.
- the_session_page: the focus summary, the bar out of view, the failed landing, the other dates en/de, the club name at 320, tabbing onto the bar.
- tips: the 390 visit.

Wider visits keep classic bars. Tidy's signup-table test asserts `scrollbar > 0` from 768 to 1440, and no visit lies between 431 and 599.

Two files opt into overlay above 430, because their numbers were measured without bars:
- the a-list's `on_a_phone` visits (320 to 1280, Ruling 4660d);
- **every own_font visit**. TRUE_WIDTH hid the bars at every width. Without overlay, `test_in_chromium_a_wide_font_never_scrolls_sideways[1280]` measures 1265 and fails its `== 1280`.

Each file passes `"overlay": True` through a local two-line `in_chromium` wrapper.

**5125 — 5106: the converted run.** The integ baseline over the 17 Chromium files: 1927 passed, 1
skipped.

Converted (5123 and 5124, before own_font's overlay): 1925 passed and 2 failed.
- own_font[1280]: fixed by 5124. All own_font Chromium tests then pass, including axe with AXE_CORE set.
- session_picture_colours' `test_in_chromium_the_flight_to_the_page_keeps_the_tint`: it uses harness 3, which this round does not change. It failed once at load average 12 and passes alone, so it is flaky under load and not caused by this round.

No converted phone-width test found a bug.

**5126 — 5106: the guard test, as I ran it.** In `tests/test_true_width.py`:
- Build the flag string (`"--hide" + "-scrollbars"`) and the style regex (`webkit-scrollbar\s*\{\s*display\s*:\s*none`). Search every `tests/test_*.py` except tidy and the guard itself; otherwise the guard finds its own text.
- FORCED_VISIT, SCHEMED_VISIT and PLAYED each differ from VISIT.
- On a session page with a 200-paragraph description, visits at 320, 430, 431, 600 and 1280, plus 1280 with overlay, measured `clientWidth` [320, 430, 416, 585, 1265, 1280]. The test asserts all six; the draft's guard asserts only 320 and 1265.

**5127 — 5101 in its real place: it holds.** I appended the block to status.css (2419 B) and put
the rule inside admin-glance's forced block (4718 B), then served them on 8754 at 390 px in forced
colours, light and dark. Pages checked:
- the session page with room (0/15), few (4/7) and full (15/15);
- the start page («Erste Schritte» at 75 %; «Demnächst» with full, few and three empty);
- the sessions list (15 bars).

Results:
- Every fill computes the probe's Highlight: `rgba(5, 0, 73, 0.8)` in light, `rgba(0, 230, 255, 0.8)` in dark.
- The families' bar has `outline: solid 1px` CanvasText.
- The admin bars have a 1 px CanvasText border.
- Without forced colours, every fill is as before.
- On integ, every fill is Canvas and the families' bar has no edge.

Screenshots are bc96/forced-{light,dark}-{room,few,full,index,firststeps,list}.png, and before:
bc96/forcedbefore-*.png.

For the test:
- The probe span takes `forced-color-adjust: none`.
- Read the fill with `getComputedStyle(bar, "::before")`.
- «Demnächst» only draws bars for sessions with a maximum, so make room, few and full sessions with one.

**5128 — 5103: the page says it, and a waiting party is not promised a place.**
- The view sets `too_big` to the sentence `forms.too_many(session.max_people)`, or `""`, on the draft's condition.
- manage.html shows `{{ too_big }}`. So the msgid pair lives only in forms.py, with one `# Translators:` comment, and no blocktranslate copy can drift from it. My prototype used blocktranslate and renders the same text.
- Pending branch: `{% elif too_big %}<p>{{ too_big }}</p>` before `{% elif not confirm_here %}`.
- **Waiting branch: the sentence replaces `_waiting_number.html`; it does not follow it.** That sentence says «You are number 1 … If a place becomes free, you get it automatically». For this party that is false: move_up skips any party bigger than the places left (services.py:399–400), so it skips this one forever. The chip, name and numbers stay.
- «Add to calendar» gets `and not too_big`.

Measured on 8754 in German, with a pending 4+4 and a waiting 5+3 on a session of 7:
- Both confirmation links answer 302 to `/m/…/`.
- The pending page shows «Wartet auf Bestätigung» and the sentence, with no calendar link.
- On the waiting page with only the draft's change, «Sie sind Nummer 1 … erhalten Sie ihn automatisch» comes before the sentence. That is why the sentence replaces it.

**5129 — 5103: the form, as built.**
- `SignupForm.__init__` keeps `self.session`.
- `clean()` calls super, then refuses only when both numbers are valid (as NumbersForm's own check does) and their sum is over a set maximum. `MinValueValidator(1)` means the maximum is never 0.
- The code stays `NO_PEOPLE`. Its comment becomes: «the people errors: at least one, at most the session's places».

Measured: 5+3 on 7 posts back 200. The error summary links to `#id_adults`, the sentence is in
`#people-error`, and the adults field has `aria-describedby="people-error"`.

The refusal depends only on the public maximum, so the form gives the same answer for known
addresses, new addresses and the honeypot, and the rate limit is untouched. ManageForm does not
change: growing a pending party past the maximum gets the manage page's own «There are not enough
places left for that many people.»

**5130 — 5103: what the redirect removes.**
- Removing both «full» branches of confirm_result.html leaves every other outcome byte for byte.
- Two msgids go obsolete, not one: «This session is full» and «Unfortunately there are not enough places left for your sign-up, so it was not confirmed.»
- README lines 621–622: «the waiting list and the full and closed pages stay quiet» becomes «the waiting list and the closed page stay quiet».
- The new README sentence goes after line 245 («…see `docs/modules.md`.»).
- docs/modules.md lines 45–48 («The confirmation page itself calls … instead of returning `FULL`.») gain: «A party bigger than the whole session still gets `FULL`, and the page then opens the sign-up's own page.»
- Payment modules keep `FULL`.

**5131 — 5103: no way forward is lost.** Each flow, checked:
- Waiting-list joins: a party no bigger than the maximum, on a full session, gets `?wait=`, the email, then the link, then WAITING.
- Sessions with no maximum: no check.
- A series: each date has its own maximum.
- The numbers form: shrinking is always allowed; growth past the maximum is refused for pending and waiting parties alike.
- Rejoin: already refused.
- A pending party that signs up again through the form: the form refuses it first.
- The manage page's confirm button: `_confirms_here` already excludes this party.
- Started and called-off sessions: CLOSED comes first.
- Payment modules: unchanged.

A GET to `/c/` stores nothing and redirects; a link prefetcher gets the same.

Test runs:
- The 91 files that touch these paths (4500 tests): exactly the draft's seven failures.
- With the «full» branches removed: an eighth failure (listed at the end).
- The 68 files for 5101, 5104, 5105 and 5107 (6620 tests, with node): only the three expected failures (both caps and the tokens contexts).

**5132 — 5103: German.**
- Singular: «Dieser Anlass hat insgesamt %(max)s Platz. Bitte geben Sie höchstens %(max)s Person an.»
- Plural: «Dieser Anlass hat insgesamt %(max)s Plätze. Bitte geben Sie höchstens %(max)s Personen an.»

«Anlass» matches the catalogue (60 lines use it), the address is «Sie», and there is no «ß».
test_german_round96.py (xfail) checks `too_many(1)` and `too_many(7)` under
`translation.override("de")`, and the German manage page of a party that is too big.

**5133 — 5104: the rule holds, but the drafted test could not see a button.**
- Only the glow has `.sub` swatches (look_sheet.py:244–251). Rendered, the glow has 2, and second header, outlined and tinted have 0. So three of the draft's four looks test nothing.
- Copy buttons stay `hidden` unless `navigator.clipboard` exists, and http://testserver has none. The test uses SHEET_VISIT with `clipboard: true`.
- SHEET_VISIT gains one line: `if (visit.measure) found.measured = await page.evaluate(\`(${visit.measure})()\`);`.
- Looks: glow, and glow + second header + outlined + always dark. Each visit first asserts at least two visible `.sub .copy`, then the draft's five checks.

Measured every 8 px from 320 to 1280, in en and de:
- Before, the Copy sits on the «RGB 236, 217,» line and stretches it (bc96/sheet-before.png).
- After: left 0, height 44, the code is 13 px high, and the button's top is 3.2–31.8 px below the code (under its RGB line, not «2 px under the code»). Nothing scrolls sideways (bc96/sheet-after.png).

**5134 — 5105 holds.** No test quotes the comment, the template keeps 89 lines, and nothing else
says «stick».

**5135 — 5107 holds, with the eye icon centred.**
- The recursive extend works. The sessions list links its sheets in this order: changelists.css, admin-lists.css, admin-glance.css, **responsive.css**. So the drafted test «the admin-glance link comes last» would fail. Test instead: admin-glance after admin-lists and before responsive.css.
- Lists that link it: users, groups, categories, sign-ups and sessions, plus their popups. Pages that do not: the start page, change, add, attendance and appearance.
- With the drafted rule, Django's `.viewlink`/`.hidelink` keep `background-position: 0 1px`. In the 24 px box the eye then sits about 4 px above «Anzahl anzeigen» (text top 4 px; bc96/after-filter-top.png).
- The rule becomes `#changelist-filter a{display:flex;align-items:center;min-height:24px;background-position-y:center}`, which computes to `50%` (bc96/fixed-filter-top.png). The sheet is 287 B, under the cap of 300.

axe results (sessions, sign-ups and users lists, searched and filtered):
- After, light and dark, at 320, 390, 1024 and 1280: no violations.
- At 768, one target-size node remains, a row checkbox, on **both** the sessions list (`input[value="7"]`) and the sign-ups list. The draft names the sign-ups list only. Before the change the same lists had 9 and 15 nodes at 768.
- Before the change, the lowest filter link was 17 px, and the total link failed link-in-text-block on searched lists.

The tests add:
- the eye's `background-position-y` is `50%`;
- the total link test needs `?q=` in the URL.

**5136 — Rounds 92–94, which are built first.**
- Round 92 rewrites `test_in_chromium_the_four_styles_light_and_dark`, drops buttons.css's forced bar rule (test_button_style) and re-pins `INDEX_BEFORE` in test_lists_that_fit. Both button tests are on 5124's list, so this round's harness will run 92's versions without bars at 390. Rebuild and re-run them in task 1, not 92's originals. This round's cap change in test_lists_that_fit sits beside 92's pin; merge by hand.
- Round 94 adds editor Chromium tests at 390 and 320 (focus ring, wrapping cards, forced colours, axe). If they go through VISIT, 5123 lays them out at their true width and checks it.
- Rounds 92 and 93 move README paragraphs (lines 457 and 695). Place 5130's README edits by their words, not by line numbers.
- None of rounds 92–94 touches status.css, admin-glance.css, sheet.html, signups/forms.py, manage.html or confirm_result.html.

**5137 — The plan.**
- Task 1 runs all 17 Chromium files and rounds 92–94's Chromium tests. If the flight test fails, re-run it alone before counting it as a failure.
- Task 3 updates eight tests, not seven. It puts the msgids in forms.py only, and builds the waiting branch as 5128 says.
- Task 4 extends SHEET_VISIT (5133).
- Task 6 uses the rule in 5135, checks the link order against responsive.css, and records the 768 px node on both lists.

### Every existing test to update

- tests/test_organisers_pages_tidy.py: `VISIT` (5123); add `PHONES`.
- tests/test_a_list_that_is_a_list.py: remove `PHONE`, `on_a_phone` and the `VISIT` import. These tests pass `"overlay": True`:
  - `test_on_a_phone_a_fifteen_letter_title_stays_whole_beside_the_tile`
  - `test_the_other_dates_are_one_row_with_all_n_dates_at_its_end[de,en]`
  - `test_the_home_series_row_is_one_row_in_german[list,cards]`
- tests/test_heading_style.py: `PHONES` (now imported), `HIDE_THE_SCROLLBARS` removed, `measure_the_headings`.
- tests/test_own_font.py: `TRUE_WIDTH` keeps only `await document.fonts.ready;`. Every tidy-harness visit gets overlay:
  - `test_in_chromium_a_wide_font_never_scrolls_sideways[320,1280]`
  - `test_in_chromium_a_static_file_is_never_thickened`
  - `test_in_chromium_the_editors_sample_is_drawn_in_the_file`
  - `test_in_chromium_the_sheets_heading_sample_is_drawn_in_the_file`
  - `test_in_chromium_axe_finds_nothing_in_the_editor_with_and_without_a_file`
- tests/test_status_chips.py:
  - `test_the_sheet_stays_within_its_cap` (2450);
  - `test_the_tokens_are_set_as_site_css_sets_its_own` (adds the forced-colours context);
  - **`test_the_confirmation_pages_waiting_list_hero_is_the_violet_too`**: it slices up to `{% elif outcome == "full" %}`, so slice up to the next `{% else %}` instead.
- tests/test_lists_that_fit.py: `test_the_sheet_stays_within_its_cap` (4800).
- tests/test_moment_of_joy.py: `OUTCOMES["full"]`, plus:
  - `test_without_the_celebration_the_page_is_byte_for_byte_as_before[full]`
  - `test_with_the_setting_on_the_other_outcomes_are_as_before[full]`
  - `test_a_full_session_does_not_celebrate`
- tests/test_saved_titles_links.py: `test_the_confirm_page_title_is_its_heading_and_the_session[full-This session is full]`.
- tests/test_waiting_list_says_so.py:
  - `test_the_form_adds_the_partys_size_when_it_would_wait[4-0-3-2-]`
  - `test_a_party_bigger_than_the_whole_session_is_promised_nothing`
- tests/test_waiting_member_pages.py: `test_party_bigger_than_the_session_is_not_put_on_the_list`.
- tests/test_look_on_one_sheet.py: `SHEET_VISIT` gains the optional `measure` line (5133).

### What the main session decided

- **5140 — the builder check stands.** Rulings 5121–5137 are accepted in full. They include
  `--hide-scrollbars` for phone visits only, placed in the shared VISIT with the guard test (5122–5126);
  the waiting page's sentence for a party that is too big (5128); the form refusing only when both
  numbers are valid (5129); and the test list with `test_status_chips`' violet hero (5137).
- **5141 — order: built beside round 93, on round 92.** Round 96 is built on the tree with
  rounds 88–92 and 95 and their fixes, while round 93 builds the editor's preview. Round 93's
  phone-width tests, if any, meet 5122's flag when the two are merged; a workaround the guard test
  bans is removed then. Round 94 is built on both.
- **5142 — German.** The implementer writes the English with xfail tests that hold 5132's German.
  The main session writes the catalogue and removes the two obsolete msgids (5130).

## 4. What the builder decided (Rulings 5160a…)

Built on 6351af1 (rounds 88–92 and 95 with their fixes; round 93 is built beside it, 5141), with
Django 5.2, Playwright 1.63.0 and axe-core 4.14.1 (the builder check's copy in the scratch folder).

- **5160a — The facts on this tree.** status.css 2193 B (cap 2300), admin-glance.css 4644 B (cap
  4700), the «sticks» comment on session_detail.html line 34, and sheet.html's lines 17, 129 and
  198 are as 5121 says. Since 953080c, round 92 added an eighteenth Chromium file,
  `tests/test_colours_that_stay_alive.py`. Its `SCHEME_VISIT` is built from VISIT (on
  `const page = await context.newPage();`), and its `WALK` hid the scrollbars itself, with a
  `::-webkit-scrollbar{display:none}` style, at `innerWidth <= 430` (citing 4371a). Round 92 also
  rewrote test_button_style's `test_in_chromium_the_four_styles_light_and_dark` (390 px) and the
  forced bar, and its own bar test runs at 390. These are the round 92 tests 5136 means.
- **5160b — Round 92's own style goes; no converted test found a bug.** VISIT now lays every visit
  up to 430 px out at its width, and the guard (5126) bans the style, so `WALK` loses it and its
  comment says why. `SCHEME_VISIT` joins FORCED_VISIT, SCHEMED_VISIT and PLAYED in the guard's
  check that each script found its anchor. Before task 1, the 18 Chromium files gave 2192 passed,
  1 skipped. After tasks 1–3, the same files with test_true_width and this round's tests gave 2211
  passed, 1 skipped (own_font's axe test, which needs AXE_CORE). Round 92's rewritten button tests,
  its filled bar and its dark pairs passed at their true width, so there was nothing to fix. This
  tree has no round 93 or 94 tests.
- **5160c — The harness as built.** As 5123. The overlay check's error names the address, the
  width and the width laid out. The guard also asserts PHONES is 430, that VISIT names the flag
  once, and that it holds the check. own_font's two-line wrapper is named `in_chromium` and wraps
  tidy's (imported as `tidy_in_chromium`), so its six visits keep their calls; TRUE_WIDTH keeps
  only `await document.fonts.ready;`. The a-list's fifteen-letter test passes `"overlay": True`
  at 320 as 5137 lists it, though 320 is a phone's anyway.
- **5160d — 5103, the form.** `too_many(max_people)` is a function at module level in forms.py:
  one `ngettext` with the two literal msgids, its `# Translators:` comment on the line above.
  views.py imports it for the page (5128), so the pair exists once. `SignupForm.clean()` runs
  NumbersForm's check first, then refuses only with a session, a maximum and two valid numbers
  (5129). NO_PEOPLE's comment now names both people errors. The preview (no session) and a
  session without a maximum count nothing.
- **5160e — 5103, the pages and the tests.** The redirect comes straight after
  `confirm_signup`. In manage.html's pending branch, `{% elif too_big %}` carries a `{# #}`
  comment; the waiting branch is
  `<p>{% if too_big %}{{ too_big }}{% else %}{% include "signups/_waiting_number.html" %}{% endif %}</p>`,
  so every other waiting page keeps its bytes. `change_numbers` has one condition for pending and
  waiting. The eight tests of 5137 changed as listed. test_moment_of_joy's OLD_TEMPLATE keeps its
  «full» branch, because it is 7fd96a3's template pinned by its blob id; only OUTCOMES and the
  two parameters lose «full». The README sentence is a paragraph of its own after the
  waiting-list paragraph. Over the 98 non-Chromium files that touch these paths (4174 tests),
  only tasks 4–6's own tests, not yet built, failed.
- **5160f — 5104, the test.** The looks are the glow, and the glow with the second header
  (#1d3557), outlined buttons and always dark. Before the rule, the test fails from 600 px on,
  where the Copy sits beside «RGB …». At 320–390 px the line was already too narrow for it, so it
  wrapped to the line's start. After the rule, every width passes in en and de.
- **5160g — 5107, as built and measured.** The template is §2's one line. The sheet is 5135's,
  287 B, and test_loose_ends pins its cap of 300 and its two rules. Django shows the «N total»
  link only when a search leaves rows out, so the Chromium test adds a second session and a
  second user. axe was run on port 8774 over the sessions list (plain, searched, with counts),
  the sign-ups list (plain, searched) and the users list (plain, searched), light and dark. At
  320, 390, 1024 and 1280 px it found no violations, and the lowest filter link was 24 px. At
  768 px, one target-size node remains, a row checkbox, on both the sessions list
  (`input[value="7"]`, `input[value="34"]` searched) and the sign-ups list (`input[value="21"]`).
  That is Django's squeezed table beside the filter (5135). It is recorded, not fixed.
- **5160h — Caps and pins.** status.css: 2300 to 2450 (test_status_chips, naming 5101).
  admin-glance.css: 4700 to 4800 (test_lists_that_fit). admin-lists.css is new, with a cap of
  300. No page hash, pinned page or SHA moved. site.css and signup-bar.css are not touched.
- **5160i — Words.** The new msgid pair is «This session has %(max)s place in all. Please enter at
  most %(max)s person.» / «This session has %(max)s places in all. Please enter at most %(max)s
  people.». The obsolete pair is «This session is full» and «Unfortunately there are not enough
  places left for your sign-up, so it was not confirmed.». Neither catalogue is touched (5142).

## 5. Code review (Rulings 5161a…)

A read-only review of 2652a2b found no High finding, one Medium and four Low. It ran 9,373
non-Chromium and 2,244 Chromium tests on an exported copy, and confirmed the following:
- **The too-big party, end to end:** the refusal in both languages and numbers; a 302 for GET,
  HEAD and prefetch with nothing stored; the party's page; and the way back to confirming once
  the party fits.
- **The harness:** 921 phone visits lay out at their stated width, and 284 tall wide visits keep
  their bars.
- **Forced colours:** every bar, on members' pages and in the admin.
- **The admin lists:** no recursion, the right sheet order, 24 px filter links, and axe-core clean.

The main session rules:

- **5161a — «My sign-ups» keeps no promise the page took back (M1).** `_entry` in
  `signups/messages.py` still gave a too-big waiting party its number and a too-big pending party
  «Confirm sign-up», whose link now only redirects. When `services.too_big(session, party_size)`
  holds for a pending or waiting sign-up, the entry:
  - links to its own page (`urls.manage`);
  - says `forms.too_many(max)` as its status;
  - offers «Change the numbers» (the existing msgid, «Personenzahl ändern»).

  This holds in both parts of the email and in both languages. §2's «Emails are unchanged» is
  corrected to «the confirmation email is unchanged».
- **5161b — No phone visit opts out (L1).** VISIT reads
  `const overlay = visit.width <= PHONES || visit.overlay === true;`, so `"overlay": False` at a
  phone width no longer removes the true width. The guard rejects `"overlay": False`.
- **5161c — The guard reads everything (L2).** It scans `tests/**/*.py`, including conftest.py and
  the helpers, and the whole of tidy's file apart from VISIT. It asserts that each anchor's
  replacement is present, not just one of the two.
- **5161d — The party's page names the maximum (L3).** When a pending or waiting party grows past
  the whole session on its own page, the error is `too_many(max)`, as on the sign-up form.
  Growing past the places left keeps today's words.
- **5161e — «Kopieren» stays inside its swatch (L4).** In German the Copy button was 1–13 px wider
  than its swatch at 320–343 and 648–656 px. The button gets `max-width: 100%`, with less inline
  padding where it needs it, so the one word fits. The test measures the right edge too, every
  8 px from 320 to 1280, in both languages.

## 6. What the fixer decided (Rulings 5162a…)

Fixed on 0df8301 (2652a2b with §5), with Django 5.2, Playwright 1.63.0 and its Chromium.

- **5162a — 5161d: the numbers form, for pending and waiting parties only.** The sentence takes the
  place of «There are not enough places left for that many people.» when the page's numbers form
  (`update`) asks a pending or waiting party for more than the session's maximum. A confirmed
  party is refused only for the places left, also past the whole session, and a cancelled party
  signing up again past it (`rejoin`) is refused by `rejoin_signup` before any numbers change:
  both keep today's words, as 5161d names pending and waiting parties only. The tests pin both
  sides.
- **5162b — 5161a: the entry as built.** In `_entry`, a pending or waiting party bigger than the
  session comes first, before `would_wait` and the waiting number, so its entry costs no SUM and
  no COUNT. Its link is `urls.manage` without a fragment, as 5161a says. «Change the numbers» was
  only the page's heading and had no `# Translators:` comment; it now has one, in messages.py,
  that names both uses. No msgid is new.
- **5162c — 5161e: the sides follow the cell.** `.copy` gains `max-width: 100%`, and
  `.swatches:not(.chips) .copy` gets `padding-inline: clamp(.25rem, (100% - 4.5em) / 2, .75rem)`.
  - In a cell narrower than 4.5em + 1.5rem (78 px), the sides are half of what the cell leaves
    beside 4.5em. «Kopieren» is 4.4em in the test's system font and 4.1em in the worst look's
    legible font.
  - The percentage is the dd's own width, so the rule holds with classic scrollbars, at any zoom
    and in any font, for a word up to 4.5em. A longer one is still held inside its swatch by
    `max-width`.
  - It follows the cell, not the word, so in the same narrow cells the English Copy gets narrower
    sides too (8 px at 320 px). Media queries would have tied the rule to the viewport, which is
    15 px wider than the page with classic scrollbars.
  - A dark colour's row sizes its Copy's column to the button, so a percentage there would resolve
    against itself and leave 4 px sides. Those buttons keep .75rem; they had room at every width.
  - Measured with the three looks of the test, in en and de, every 8 px from 320 to 1280 and every
    1 px from 300 to 345 and 636 to 668, with phones' and with classic scrollbars: no Copy goes past
    its swatch, and from 320 px each word is at least 8 px inside its button's sides.
  - Below 320 px with classic scrollbars (285–293 px laid out), the worst look in German scrolls
    sideways, before this change and after. That is not the Copy, and it is outside 5161e's range.
- **5162d — 5161e: the test.**
  - SHEET_VISIT gains a `widths` list: the page, loaded once, is resized to each width in turn and
    measured again (one load in place of 121).
  - 5104's test now runs every 8 px from 320 to 1280 for each look and language. It checks every
    visible Copy (the main swatches', the small ones', the dark colours'): its right edge against
    its swatch's (±0.5 px), and its word at least 4 px inside its sides. Then it prints the sheet to
    A4, which stays one page.
  - Its looks gain round 86's worst case (WORST, without the logo).
  - Before the fix it failed in German at 320 and 328 px, with the button 3–7 px past its swatch;
    English passed.
- **5162e — 5161b and 5161c: the guard.**
  - `others()` reads every `.py` under tests/ except the guard itself, and tidy's file with
    VISIT's own text taken out (asserted to occur in it once).
  - The guard's own file is not read: its Chromium test passes `"overlay": False` at 320 on purpose
    and measures 320 (305 before the fix).
  - The anchors test rebuilds each script from VISIT with its listed replacements and asserts that
    the result is the script. So every anchor is found, both of PLAYED's, and every replacement is
    there.
  - In a scratch run, three things were planted: the flag in conftest.py, `"overlay": False` in
    test_small_things.py, and a broken second anchor in PLAYED. The old guard passed all three; the
    new one failed each.
- **5162f — Seen, not changed.** At 320 px in German the swatches' names break inside words, as
  before this round: «Schaltfläche|n», «Umrandunge|n», «Seitenhinter|grund», «Zurückhalte|nder
  Text», and «Vereinsfarbe|, wie gewählt» (the dt's `overflow-wrap: break-word`). It is outside
  5161e and is left for a later round.
- **5162g — The full suite** on this tree (87606da): 11682 passed, 1 skipped. No new msgid.
