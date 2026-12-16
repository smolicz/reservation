# Round 26: the right address

Status: spec. Rulings 265–278. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

A family signs up, mistypes its email address, and waits. The confirmation link goes
nowhere, so the sign-up never counts, and the family finds out on the day. The organiser
cannot help: the address is wrong in the list too. A walk through the member pages at
390 px (light and dark) also showed three smaller rough edges:

- "Check your email" does not say *which* address it wrote to, so a typo stays unseen.
- In the cards on the confirm and manage pages the place wraps as "Kirchgemeindehaus,
  Saal / 2 · Karte öffnen": the map link drags the end of the place onto a second line.
- The people line reads "Erwachsene: 1 · Kinder: 1", and on the manage page
  "Test Familie — Erwachsene: 1 · / Kinder: 1" breaks mid-sentence.

Research:

- An inline "Did you mean …?" hint for mistyped mail domains is cheap and does not get
  in the way. Kicksend reported half as many bounced confirmation emails after adding
  one ([freeCodeCamp](https://www.freecodecamp.org/news/over-before-it-started-how-to-not-bounce-mistyped-user-emails-69be32408f21)).
  That is one company's figure, not a study. The hint should never block sending.
- A "check your email" screen should name the address and offer a way to correct it on
  the spot ([SaaSFrame](https://www.saasframe.io/blog/email-verification-ux-examples),
  [AppMaster](https://appmaster.io/blog/passwordless-magic-links-ux-security-checklist)).

## 2. What members see

### 2.1 A hint under the email field

When the email field loses focus (and on input once a hint is showing), a script looks
at the part after the last "@". If it looks like a typo of a common mail domain, a line
appears directly below the field:

> Meinten Sie **anna.meier@gmail.com**?

The address is a button. Pressing it puts that address in the field, hides the line and
moves focus back to the field. Typing on hides or updates the line. The line never stops
the form from being sent and changes nothing on the server.

### 2.2 "Check your email" names the address

> Wir haben sie an **anna.meier@gmial.com** geschickt.
> Nicht Ihre Adresse? [Mit der richtigen Adresse nochmals anmelden](…)

The link goes back to the session page. There the form is already filled with the name,
the address (selected, with focus in the field) and the numbers the family typed, so only
the typo needs fixing.

Without JavaScript, or in a new tab, these lines are absent and the page is as today.

### 2.3 Tidier detail lines

- The map link sits on its own line under the place, wherever the facts block appears:
  the session page, the confirm page and the manage page.
- The people line uses words: "1 Erwachsener · 1 Kind", "2 Erwachsene", "3 Kinder".
- On the manage page the name has its own line above the people line.

### 2.4 A session that has taken place

A session that has ended still says "Sign-up for this session is closed.", offers
"Add to calendar" and shows a full capacity bar. A family that opens an old link wants
to know it is over, and what comes next. It now says "This session has taken place.",
without the calendar link and the bar. Below it, and below "This session has been
cancelled.", a link leads to the coming sessions.

## 3. Rulings

- **Ruling 265 — client side only.** The typo hint is a suggestion computed in the
  browser. The server does no new check and never rejects an address for its domain.
  No library is added; the script is written for this app (about 100 lines).
- **Ruling 266 — the domains.** Two lists.
  - *Suggested* (the common ones in Switzerland; a hint only ever points at one of
    these): gmail.com, bluewin.ch, gmx.ch, gmx.net, hotmail.com, hotmail.ch,
    outlook.com, icloud.com, yahoo.com, sunrise.ch, hispeed.ch, protonmail.com.
  - *Known* (never "corrected"): every suggested domain, plus googlemail.com, gmx.de,
    gmx.at, gmx.fr, gmx.li, hotmail.de, hotmail.fr, hotmail.it, outlook.de, outlook.fr,
    outlook.it, live.com, live.fr, msn.com, me.com, mac.com, yahoo.de, yahoo.fr,
    yahoo.it, swissonline.ch, bluemail.ch, proton.me, pm.me, web.de, t-online.de,
    aol.com, posteo.de, posteo.net, libero.it, orange.fr, free.fr. These are real
    addresses near a suggested domain, among others in the French- and Italian-speaking
    parts of Switzerland and next door, so hotmail.it is never turned into hotmail.ch.
- **Ruling 267 — when to suggest.** Lower-case the domain. No hint if it is a known domain
  or has no dot. Otherwise compute the optimal-string-alignment distance (Levenshtein
  plus swapping two neighbouring letters) to each suggestion domain. Suggest the closest
  one if its distance is 1, or 2 when the typed domain is at least 7 characters long.
  On a tie, no hint. Else, if the domain ends in a mistyped top level (`.con`, `.cmo`,
  `.comm`, `.cm`, `.om`, `.vom`, `.xom` for `.com`; `.chh`, `.hc`, `.cg`, `.vh` for
  `.ch`; `.ner`, `.nte` for `.net`), suggest the same domain with that top level fixed.
  The part before "@" is kept exactly as typed, case included.
- **Ruling 268 — the wording.** "Did you mean {address}?" is one translatable string.
  The template renders it with the literal placeholder `{address}` (a translator comment
  says to keep it) into a `data-` attribute on the field. The script splits on the
  placeholder and puts the button in its place, so word order can differ per language.
- **Ruling 269 — accessible hint.** The line is `<p class="mail-hint" id="mail-hint">`
  holding a polite live region and the button, `hidden` when empty. The field's
  `aria-describedby` gets `mail-hint` added (kept after existing ids). The button has
  `type="button"` and its visible text (the full suggested address) is its name. It is a
  real button, styled like a link, with a target of at least 24 px. Error styling is not
  used: this is a hint, not an error.
- **Ruling 270 — what is remembered, and where.** When the form is sent and the browser
  has accepted it (the `submit` event), the script stores name, address, adults and
  children in `sessionStorage` under `signup:<public_id>`. The store belongs to the tab:
  it is never sent to the server, and it is gone when the tab closes. A storage error
  (private mode, full quota) is ignored silently.
- **Ruling 271 — the full address.** The sent page shows the whole address, not a
  masked one. A masked address hides exactly the typos this is for. The page only shows
  it in the tab where it was just typed. The address is set with `textContent`, never
  as HTML.
- **Ruling 272 — correcting.** "Sign up again with the right address" links to
  `<session url>#fix-address`. On a session page with that hash and a stored entry for
  this session, the script fills name, address and the two numbers (through the field
  values, so the − and + buttons follow), selects the address and focuses it. If the
  session no longer takes sign-ups, the form is not there and nothing happens. The
  wrong sign-up needs no clean-up: it is waiting for confirmation, holds no place, and
  is removed with the old data.
- **Ruling 273 — privacy page.** A new sentence follows the cookie paragraph:
  "After you sign up, your browser keeps what you typed in the form until you close the
  tab, so the next page can show your address and you can correct it. It is not sent
  anywhere." It is a new msgid; the existing sentence stays as it is.
- **Ruling 274 — the map link line.** In `_session_facts.html` the link becomes its own
  line under the place, aligned with the place text: the " · " goes away. Tap target at
  least 24 px tall. The link's text and `rel` stay as they are.
- **Ruling 275 — people in words.** The confirm page (both blocks) and the manage page
  (both blocks) use the existing plural msgids "%(n)s adult/adults" and
  "%(n)s child/children", joined by " · ". A part that is 0 is left out. If both are 0
  (an organiser can save that), it shows "%(n)s person/people" with 0. The manage page
  puts the name on its own line above, in its own element. The old msgids
  "Adults: … · Children: …" and "{name} — Adults: …" go out of these templates; emails
  are not touched.
- **Ruling 276 — scope.** No model change, no migration, no new view, no new setting.
  One new static file (`signups/static/signups/address.js`), loaded on the session page
  when it takes sign-ups (open or full) and on the sent page. The sent page gets the
  session's `public_id` in a `data-` attribute.

- **Ruling 277 — a fifth state.** `_session_state` returns `"over"` when the session has
  ended (`ends_at <= now`), checked after "cancelled" and before "closed". "closed"
  stays for a session that has started but not ended. For "over": the notice
  "This session has taken place." with the clock icon, no add-to-calendar link, no
  capacity bar, no form. The picture, the facts and the description stay. A session
  without an end time does not exist (the field is required), so no fallback is needed.
- **Ruling 278 — a way on.** On "over" and "cancelled", a link to the home page follows
  the notice, using the existing msgid "See upcoming sessions" (German "Kommende Anlässe
  ansehen"). It is a plain link, not a button: the page has nothing else to do.

## 4. Tests

- **Python:** the session page's field carries the hint data attribute and the script
  tag (open and full), not when cancelled or past. The sent page carries the hidden
  sent-to line, the fix link to `#fix-address` and the script. The privacy page has
  the new sentence. The facts block has the map link outside the place text, with no
  " · " before it. The confirm and manage pages use word counts, leave out 0 parts,
  have the 0 and 0 fallback, and put the name on its own line. German for each new
  msgid in a German test file.
- **Session states:** "over" for an ended session (notice, home link, no calendar link,
  no capacity bar, no form). "closed" unchanged for a started, unfinished one. The
  cancelled page has the home link. Existing tests that assert "closed" text for an
  ended session are updated to "over" where that is what they test.
- **Browser (Playwright, in the test suite style the repo already uses, or a checked-in
  script if the repo has none):**
  - The typo table in the suggestion function: gmial.com, gmai.com, gmail.co,
    gmail.con, bluwin.ch, bluewin.cj, hotmial.com, gmx.cg, icloud.co, outlok.com and
    verein.con all get the expected suggestion.
  - No hint for: gmx.at, web.de, verein-sonnenberg.ch, schule-bern.ch, gmail.com,
    BLUEWIN.CH, a@b, and a domain without a dot.
  - Pressing the suggestion fixes the field, and the line goes away.
  - Sending stores the entry. The sent page shows the address. The fix link refills the
    form with focus on the selected address.
  - axe at 390 px light and dark with the hint showing.

## 5. Out of scope

- Checking that a domain has mail servers (DNS) — needs the network on every sign-up.
- Resending the email from the sent page — signing up again already does that.
- Changing the address of a confirmed sign-up on the manage page.

## 8. Builder check (read-only) and what it settles

A read-only pass against the code found the following. Each point is now part of the
spec.

1. **CSS budget.** `tests/test_friendly_edges_css.py` caps `site.css` at 17000 bytes,
   with about 100 bytes left (round 24 raises it to 18000 in four tests). The round
   raises the cap by the least it needs, in steps of 500, in every test that holds it.
   New rules use new selectors only; existing selectors are not edited, so the tests
   that look rules up by exact selector keep passing. Any `font-size` must be one the
   `font_sizes` check already allows.
2. **aria-describedby.** The email field has none today, and the help text has no id.
   The form sets `aria-describedby="email-help mail-hint"` on the email widget in
   `SignupForm.__init__`. The template gives the help paragraph `id="email-help"` and
   renders an empty `<p class="mail-hint" id="mail-hint">` holding a permanent
   `role="status"` span, so the live region exists before it speaks. This changes
   Ruling 269: the paragraph is not toggled with `hidden`. It is empty (and takes no
   space) until the script fills the span. `tests/test_first_steps.py:426` asserts no
   `aria-describedby` on some page, so check that it is not the session page.
3. **Script tag.** Add `<script src="{% static 'signups/address.js' %}" defer></script>`
   *after* the steppers tag, in the same open-or-full condition. Leave the steppers tag
   exactly as it is (`test_design.py:132`). The sent page gets `{% load static %}` and
   a `scripts` block.
4. **Strings.** Use `{% translate "Did you mean {address}?" %}` (not blocktranslate),
   with a `{# Translators: keep {address} #}` comment, in a `data-` attribute. The sent
   page uses the same `{address}` split for "We sent it to {address}." The fix link
   text "Sign up again with the right address" and "Not your address?" are plain
   msgids.
5. **Sent page context.** `session.public_id` is enough, and no view change is needed
   for the address part.
6. **Stale entries.** The entry is written on `submit`, also when the server then
   rejects the form (429, invalid, closed) or the honeypot path leads to the sent page.
   Accepted: the next successful submit overwrites it, and the address shown was typed
   in this tab for this session. The script also removes the entry when the session
   page is shown with errors in the form (`.errorlist` present, or a non-field error),
   so a failed attempt never shows on a later sent page.
7. **Steppers.** Setting `value` fires no event. After filling each number field, the
   script dispatches `new Event("input", {bubbles: true})`, as `steppers.js` does
   itself, so the − and + states follow. `steppers.js` is not edited (its size and
   strings are tested).
8. **Old people lines.** `tests/test_design.py:121-123` and
   `tests/test_waiting_member_pages.py:99` assert the old member-page strings, and are
   rewritten to the word counts. The emails, the admin attendance list and their
   msgids ("Adults: …") stay. The manage page msgid "%(name)s — Adults: …" goes out of
   use and is dropped from the .po by `makemessages --no-obsolete`.
9. **Plural msgids.** Use exactly
   `{% blocktranslate count n=signup.adults %}{{ n }} adult{% plural %}{{ n }} adults{% endblocktranslate %}`
   (and child/children, person/people) so the existing German entries are reused.
10. **0 and 0.** Only reachable through the admin. Test it with
    `make_signup(adults=0, children=0)`. Also test the one-sided cases ("2 adults" alone,
    "3 children" alone).
11. **Map link markup.** `tests/test_map_link.py:171-174` asserts
    `<span>{PLACE} · <a …>Open map</a></span>` and is rewritten to the new markup. The
    link text and `rel="noreferrer"` stay (`test_map_link.py:188`,
    `test_german_round13.py:43`). `.facts dd` and `.party` are flex rows with an icon.
    The place and the link sit in one `<span>`, and the link is `display: block` with
    `min-block-size: 1.5rem`. Check at 390 px.
12. **Browser tests.** There is no Playwright or axe in the test suite, and no browser
    in the venv. Settled:
    - The suggestion function is pure, so it lives in `address.js` behind a tiny export
      guard (`if (typeof module === "object") module.exports = {suggest: …}`). A pytest
      test runs the typo table through `node` with `subprocess`, and is skipped when
      `node` is not on PATH.
    - The fill, focus, sessionStorage and axe checks run by hand with the machine's
      Chromium, and their results go into the report. No browser test is checked in.
13. **No external URLs** in `address.js`, comments included
    (`test_no_external_urls_in_static_or_templates`).
14. **CSP.** HTML pages have none, so nothing blocks the script.
15. **Privacy.** The new sentence is its own `<p>` after the cookie paragraph. Check
    `tests/test_previews_privacy.py` for exact assertions.
16. **Edge cases.**
    - No "@", an empty domain, or a domain without a dot gives no hint.
    - Use `focus()` then `select()`.
    - `#fix-address` has no target element. The script reads `location.hash` and,
      after filling, replaces the hash with `history.replaceState`, so a reload does
      not refill the form.
    - On a full session the waiting-list form is filled the same way.

**Rulings 277–278 (checked by me against the code).**

- `_session_state` is used only by `session_detail`.
- `tests/test_member_share.py::test_no_share_button_when_full_closed_or_cancelled`
  builds an ended session and only asserts that there is no share button, which still
  holds.
- No test asserts the "closed" notice text. Add tests:
  - "over" shows the notice and the home link, with no `cal-link`, no capacity bar and
    no form;
  - a session that has started but not ended keeps "Sign-up for this session is
    closed." and the calendar link;
  - a cancelled session shows the home link.
- "See upcoming sessions" exists in the .po ("Kommende Anlässe ansehen").
- The view needs `"over"` in `_session_state`, a one-line change, so "no view change"
  in §8.5 applies to the sent page only.

**Addendum from the builder check for 277–278.**

- In the template, the calendar paragraph (line 12) and the capacity include (line 16)
  change from `state != "cancelled"` to also exclude `"over"`.
- Before the "closed" branch, add `{% elif state == "over" %}`.
- Both "cancelled" and "over" end with `<p class="way-on"><a href="{% url 'home' %}">…</a></p>`.
- The hero's `is-cancelled` class stays for cancelled only.
- The German for "This session has taken place." is "Dieser Anlass hat stattgefunden."
- `tests/test_poster.py:194` is a poster page and is not touched.
- Factories default `ends_at` to `starts_at + 2h`, so tests pass both times.

## 9. After the build

- **Ruling 266, amended.** gmx.com and protonmail.ch join the known list. Both are real
  (protonmail.ch is Proton's Swiss domain), and without them the hint "corrected" them
  to gmx.ch and protonmail.com.
- **The builder's own choices, accepted.**
  - A tie gives no hint at all, not the top-level fix.
  - The hint text lives in `forms.py` via `gettext_lazy`.
  - With an error, `aria-describedby` keeps Django's error id first.
  - While the Sign up button is being pressed, the hint waits until the click, so it
    never moves the button away under the pointer.

## 10. Final review and what it settles

The final review (browser at 390 px, node probes of `suggest()`, full suite) found no
critical problem. Its findings are settled here.

- **Ruling 301 — real domains stay as typed.** mail.com, email.com and ymail.com join the
  known list. For the providers that have a domain per country (hotmail, outlook, live,
  yahoo, gmx, msn), a typed domain with exactly the provider's name and a top level of
  two letters is taken as real, unless those two letters are one of the listed mistypes
  (`cm`, `om`, `hc`, `cg`, `vh`). So hotmail.es, hotmail.pt, hotmail.be, outlook.es and
  yahoo.co… (`co`, a real top level) get no hint, while hotmail.cm and gmx.vh still do.
  Clubs in Switzerland have many families from Spain, Portugal and Italy; sending their
  confirmation to a stranger is the failure this round exists to prevent.
- **Ruling 302 — one announcement, not one per key.** While a hint is showing, typing
  that changes the suggestion clears the line; leaving the field shows it again. Typing
  that keeps the same suggestion leaves the line alone. The live region therefore speaks
  at most once per visit to the field.
- **Ruling 303 — long addresses wrap.** `.mail-hint button` and the sent page's address
  get `overflow-wrap: anywhere`, so a 43-character address never makes the page scroll
  sideways at 320 px. The "?" stays inside the button with the address.
- **Ruling 304 — no hint after Sign up.** The existing `submit` listener sets a flag; the
  deferred hint does not appear once the form is on its way.
- **Ruling 305 — the map link is as wide as its words.** `.facts .map-link` keeps its own
  line but gets `width: fit-content`; the empty space beside it is no longer a link.
- **Ruling 306 — the refilled form shows its hint, then forgets.** After "Sign up again
  with the right address" refills the form, the hint for the refilled address shows at
  once (the reason the family came back). The stored entry is then removed: it has done
  its work, and a reload of the form brings nothing back.
- **Ruling 307 — wording.** English: "We sent the email to {address}." German stays "Die
  E-Mail ging an {address}."
- **Ruling 308 — the privacy sentence says "this tab only".** English: "After you sign up,
  your browser keeps what you typed in the form, in this tab only, so the next page can
  show your address and you can correct it. None of it is sent anywhere." German: "Nach
  der Anmeldung behält Ihr Browser, was Sie ins Formular eingegeben haben, nur in diesem
  Tab. So kann die nächste Seite Ihre Adresse zeigen, und Sie können sie korrigieren.
  Diese Angaben werden nirgendwohin gesendet." Browsers that restore a closed tab restore
  its storage too, so "until you close the tab" was too absolute.
- **Ruling 309 — the end comes after the start.** `Session.clean()` refuses an end at or
  before the start, on `ends_at`: "The end must be after the start." / "Das Ende muss
  nach dem Beginn liegen." Every admin form (add, change, copy) gets it. Objects made in
  code are not checked, as before.
- **Ruling 310 — the theme preview keeps the script.** The Appearance editor's session
  preview loads `address.js` like the real page. It writes only to the admin tab's own
  storage and only if someone submits the preview form; no change.
