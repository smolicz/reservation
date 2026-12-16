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
