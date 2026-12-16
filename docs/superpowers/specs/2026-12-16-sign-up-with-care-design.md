# Round 43: sign up with care

Status: spec. Rulings 597–612. No questions were asked; every open point is decided
below as a ruling. The round comes from a fresh design critique of the families' pages
at 390px and 1280px. It found two critical problems, both confirmed in the code:

- **A failed sign-up looks like nothing happened.** The form posts to the page itself
  and the page reloads at the top. On a phone the error is about 1200px further down,
  and nothing has focus.
- **«Abmelden» acts on one tap.** Deregistering, or leaving the waiting list, has no
  second step. On a full session the place goes straight to the next family, and
  signing up again only gives a place at the back of the waiting list.

It also found smaller rough edges around the same moments: no feedback after «Save»,
tab titles that are only the club's name, a cancelled session announced below its date
and description, generic error copy, and a sign-up rule that reads like a threat.

## 1. What others do

- **The error summary.** The GOV.UK design system puts a summary at the top of a
  form that failed: it lists each error as a link to its field, and keyboard focus
  moves to it when the page loads. Each field also keeps its own message
  ([GOV.UK: error summary](https://design-system.service.gov.uk/components/error-summary),
  [GOV.UK: error message](https://design-system.service.gov.uk/components/error-message)).
- **The page title.** Systems built on GOV.UK add «Error: » to the page title, so a
  screen reader hears it first
  ([HS2 design system](https://designsystem.hs2.org.uk/design-system/components/error-summary),
  [X-GOVUK: finishing touches for forms](https://x-govuk.github.io/posts/finishing-touches-for-forms)).
- **Confirmation before a destructive action.** Confirmation prevents errors when an
  action has serious consequences and cannot be undone, but only if it is used rarely
  and says exactly what will happen
  ([NN/g: confirmation dialogs](https://www.nngroup.com/articles/confirmation-dialog/)).
  Its button names the action, not «OK»
  ([Smashing Magazine: dangerous actions](https://www.smashingmagazine.com/2024/09/how-manage-dangerous-actions-user-interfaces)).
  Deregistering from a full session is such an action; changing the numbers is not.

## 2. Rulings

### A failed sign-up lands at the form

- **Ruling 597 — the address.** The sign-up section gets `id="signup"` and the form
  `action="#signup"`, on the open page and on the waiting-list page. A failed POST
  re-renders the page, and the browser scrolls it to the form. A successful POST
  redirects as today. The URL fragment never reaches the server, and the CSRF check is
  unchanged.
- **Ruling 598 — the error summary.**
  - **Where and what.** When the form has errors, the form's first child is
    `<div class="error-summary" role="alert" tabindex="-1" autofocus>`. It holds a
    heading «Please check your details» (an `h3`, below the section's `h2`) and a list
    with one link per error, each pointing to its field (`#id_name`, `#id_email`,
    `#id_adults` for the «at least one person» error), with the error's own text.
  - **Focus.** `autofocus` gives it focus when the page loads, with no script. Its
    focus ring is the site's (site.css:64).
  - **The field messages.** Each field keeps its own message as today.
  - **The other forms.** The send error (`send_error`) and the honeypot are not
    listed: the send error has its own notice, and the honeypot never shows.
- **Ruling 599 — the title.** With errors, the page title starts with «Error: »
  («Fehler: »). The same holds on the manage page when its numbers form fails.
- **Ruling 600 — the people error sits at the numbers.** «Please enter at least one
  person.» moves from the top of the form to just below the two steppers, where the
  family fixes it. The summary links it to the adults field.
- **Ruling 601 — clear required messages.**
  - Name: «Please enter your name.»
  - Email: «Please enter your email address.»

  An invalid address keeps Django's own message. The organiser's forms are unchanged.
- **Ruling 602 — the typo hint survives the reload.** If the page comes back with an
  address in the email field, the existing «Did you mean …?» check runs once on load,
  as it does on input. The builder checks whether `address.js` already does this and
  changes it only if it does not, within its size pin if it has one.

### Deregistering asks once

- **Ruling 603 — a second step on the server, no script.**
  - On the manage page, «Deregister» and «Leave the waiting list» post
    `action=cancel` as today. Without `confirm=1`, nothing changes: the page comes back
    (200) with a confirmation in place of the button.
  - The deregister section gets `id="deregister"`, and both forms post to
    `#deregister`, so the confirmation is in view.
  - The confirmation is a card (`class="card confirm-leave"`) with an `h2`, which
    takes `tabindex="-1" autofocus` so focus lands on the question, never on the
    button. It holds a sentence on the consequence and two actions:
    - a `danger` button «Yes, deregister» or «Yes, leave the waiting list»
      (`action=cancel`, `confirm=1`);
    - a link styled as a secondary button, «Keep my sign-up» or «Stay on the waiting
      list», back to the manage page without the fragment.
  - The page title starts with «Deregister?» («Wirklich abmelden?»).
- **Ruling 604 — the sentence says what happens.**
  - Confirmed, with people waiting: «Your places go to the next family on the waiting
    list. If you sign up again, you join the end of the waiting list.»
  - Confirmed, nobody waiting: «Your places become free for other families.»
  - Pending (not yet confirmed): «Your sign-up is removed.»
  - On the waiting list: «You lose your number on the waiting list.»
  - The late-cancellation warning stays above the question when it applies.
  - The heading is «Deregister from “{session}”?» or «Leave the waiting list for
    “{session}”?».
- **Ruling 605 — only this.** Changing the numbers, signing up again and the
  organiser's actions get no confirmation (NN/g: do not overuse). A POST with
  `confirm=1` deregisters exactly as `action=cancel` does today. Any client that
  posted `action=cancel` alone (old pages open in a tab) now gets the question, which
  is the point.

### Feedback and titles

- **Ruling 606 — «Saved».** A successful change of numbers redirects to the manage
  page with `?saved=1`. That page shows, above the status card, `<p class="notice
  notice-ok" role="status">` «Saved: {people}», using the existing people partial
  («2 adults, 1 child»). It uses the confirmed chip's colours. If no `notice-ok` style
  exists, the builder adds the smallest rule that reuses `--ok` and `--ok-bg`. The
  notice shows only while the sign-up is still confirmed or waiting.
- **Ruling 607 — tab titles that say where you are.** Each is followed by
  «– {club}»:
  - the sent page: «Check your email – {session}»;
  - the confirm result: its own heading and «– {session}» («You are signed up –
    Eltern-Kind-Turnen»; the waiting, full and closed outcomes likewise);
  - the manage page: «Your sign-up – {session}»;
  - a cancelled session page: «Cancelled: {session}»;
  - a session that is over: unchanged.

  These titles reuse the headings' msgids; only «Cancelled:» and «Error:» are new.
- **Ruling 608 — the sent page names the session.** Under its heading, a `p.title`
  with the session's title, linked to its page. The «Back to the session» button
  stays.

### Cancelled first, links that go somewhere

- **Ruling 609 — a cancelled or past session says so first.** On the session page,
  the «This session has been cancelled.» and «This session has taken place.» notices
  move to directly under the `h1` (after the example notice, if any), before the
  facts. The way-on link («See upcoming sessions») stays where it is. The picture
  already greys for cancelled.
- **Ruling 610 — the manage page links its session.** The session title in the
  manage card, and in the confirm result's card, links to the session's page (not the
  whole card). This is a plain text link in the link colour.
- **Ruling 611 — the confirm page leads with the calendar.** After «You are signed
  up», «Add to calendar» is the filled button and «Change or deregister» is
  `secondary`. Adding the date to the calendar is the next step; changing it is the
  exception.

### Copy

- **Ruling 612 — the rule under the form invites rather than warns.** With a cut-off
  it reads: «You can deregister until the start. Please do so at least {{ hours }}
  hours before, so another family can take your place. Later deregistrations and not
  turning up are noted.» Without one it is unchanged. The emails keep their own
  wording.

## 3. German (added by the main session after landing, proven red first)

| English | German |
|---|---|
| Please check your details | «Bitte prüfen Sie Ihre Angaben» |
| Error: | «Fehler:» |
| Please enter your name. | «Bitte geben Sie Ihren Namen ein.» |
| Please enter your email address. | «Bitte geben Sie Ihre E-Mail-Adresse ein.» |
| Deregister? | «Wirklich abmelden?» |
| Deregister from “{session}”? | «Von «{session}» abmelden?» |
| Leave the waiting list for “{session}”? | «Warteliste für «{session}» verlassen?» |
| Your places go to the next family … | «Ihre Plätze gehen an die nächste Familie auf der Warteliste. Wenn Sie sich wieder anmelden, kommen Sie ans Ende der Warteliste.» |
| Your places become free … | «Ihre Plätze werden für andere Familien frei.» |
| Your sign-up is removed. | «Ihre Anmeldung wird gelöscht.» |
| You lose your number … | «Sie verlieren Ihre Nummer auf der Warteliste.» |
| Yes, deregister | «Ja, abmelden» |
| Yes, leave the waiting list | «Ja, Warteliste verlassen» |
| Keep my sign-up | «Angemeldet bleiben» |
| Stay on the waiting list | «Auf der Warteliste bleiben» |
| Saved: {people} | «Gespeichert: {people}» |
| Cancelled: | «Abgesagt:» |
| The rule | «Sie können sich bis zum Beginn abmelden. Bitte tun Sie es spätestens {{ hours }} Stunden vorher, damit eine andere Familie nachrücken kann. Spätere Abmeldungen und Nichterscheinen werden vermerkt.» |

## 4. Tests (written first)

- **Errors.**
  - The form's `action` and the section's `id`, on the open and full states.
  - The summary appears only with errors: its links and texts, `autofocus`, and its
    position as the form's first child.
  - The title prefix.
  - The people error placed after the steppers.
  - The two required messages.
- **Deregistering.** For confirmed, pending and waiting sign-ups, a POST with
  `action=cancel` alone changes nothing and returns the question with the right
  sentence; with `confirm=1` it deregisters.
  - With people waiting and nobody waiting.
  - The late warning together with the question.
  - The title.
  - Focus on the heading.
  - «Keep my sign-up» leads back.
- **Save.** `?saved=1` after an update and the status notice. No notice without the
  parameter, or after deregistering.
- **Titles.** All the titles above.
- **Order.** The cancelled and over notices come before the facts.
- **Links.** The manage and confirm cards link their session. The confirm page's
  button classes.
- **Copy.** The rule's new text.
- **Every existing test that posts `action=cancel`** (grep the tests) gains
  `confirm=1`. Only that changes.
- **Browser check.**
  - At 390, 1280 and 320px, light and dark: a failed sign-up lands with the summary in
    view and focused, and its links move focus to the field.
  - The deregister question is in view after the tap.
  - axe-core on each new state.

## 5. After the builder check (Rulings 613–626)

The read-only builder check compared the spec with the code. Where a ruling below
contradicts one above, this section wins.

- **Ruling 613 — focus by script, the fragment without it (corrects 598 and 603).**
  - **Why `autofocus` cannot do it.** The HTML spec skips `autofocus` when the URL's
    fragment names an element, and `#signup` does.
  - **What does it instead.** The summary and the deregister question carry
    `tabindex="-1"` and `data-focus`, with no `autofocus`. One line in `steppers.js`
    focuses the first `[data-focus]` on load. That file already loads on the open and
    full session pages and on an editable manage page, which are exactly where these
    two appear. Its size pin, if any, moves by the bytes added.
  - **Without script.** The fragment still brings the form or the question into view.
  - **The browser check** confirms focus in Chromium after a failed POST.
- **Ruling 614 — no `role="alert"` on the summary.** Focus alone announces it.
  Current GOV.UK practice is focus plus `aria-labelledby` on its heading, and alert
  plus focus would announce it twice. The summary is
  `<div class="notice notice-bad error-summary" tabindex="-1" data-focus
  aria-labelledby="error-summary-heading">`, with the alert icon. It reuses the
  notice's colours, and the field `errorlist`s inside it inherit them.
- **Ruling 615 — the people error has an id.** It renders under `.numbers` as `<div
  id="people-error">` holding the errorlist, and the adults input gets
  `aria-describedby="people-error"` while it shows. The summary links it to
  `#id_adults`. The required messages of Ruling 601 go on SignupForm's name and email
  only, so NumbersForm and the manage page are unchanged.
- **Ruling 616 — the typo hint on load (makes 602 exact).** Today `address.js` checks
  only on blur, after a click, and for `#fix-address`. It gains one call at load when
  the email field has a value, stated in one line. Its pin is `< 9_000` and it is 8303
  bytes. A node test covers the load case.
- **Ruling 617 — the question's logic.**
  - In the view, `action == "cancel"` without `confirm == "1"` (and not already
    cancelled) sets `confirming` and skips the redirect.
  - The open-session guard stays: after the start, nothing happens whatever
    `confirm` says.
  - A new `services.has_waiting(session)` says whether anyone is waiting.
  - «Your places go to the next family…» shows only when someone is waiting **and**
    `moves_up_automatically()` is true. Otherwise a confirmed sign-up gets «Your places
    become free for other families.»
- **Ruling 618 — the pending sentence (corrects 604).** A pending sign-up ends as
  cancelled, with «Sign up again» offered. So the sentence is «Your sign-up is
  cancelled.» («Ihre Anmeldung wird aufgehoben.»), not «removed».
- **Ruling 619 — the question replaces the whole section.** While confirming, the
  deregister or leave section (its `h2` included) becomes the question card, with
  `id="deregister"`. The late warning moves into the card, above the sentence, so the
  page has one `h2` for this part. The first-step button's markup is unchanged; one
  test pins it.
- **Ruling 620 — CSS.**
  - `.notice-ok` sets only the colour and background (`--ok`, `--ok-bg`) and sits
    after `.notice`.
  - The summary needs only `.notice h3 { margin: 0 0 .4rem; font-size: 1rem; }`.
  - With round 41's card lines, site.css comes to about 20090 bytes: under the 20200
    cap but over the three `< 20_000` checks in test_cover_home, test_design and
    test_always_dark. Those three checks mirror the cap, so they become `<= 20_200`.
    Only the number changes.
- **Ruling 621 — titles (makes 607 exact).**
  - A cancelled session page reuses the existing «Cancelled: %(title)s» msgid, plus
    «– {club}».
  - «Error:» is followed by a space in the template, not in the msgid.
  - The «closed» notice («Sign-up for this session is closed.») moves under the `h1`
    too, like cancelled and over (Ruling 609).
- **Ruling 622 — the manage page's own errors.**
  - The numbers form posts to `#numbers`, and the «Change the numbers» heading's
    section gets that id. A failed change then lands at its error.
  - The title takes «Error:» when the numbers form fails, and when the view's `error`
    is set (not enough places, session closed).
- **Ruling 623 — «Saved» only after a change.** The update branch alone redirects
  with `?saved=1`. The notice shows only when the status is confirmed or waiting and
  no `error` is set. «Sign up again» stays a plain POST, with no question and no
  fragment.
- **Ruling 624 — tests that change.**
  - The four POSTs of `action=cancel` that expect a deregistration gain `confirm=1`:
    test_member_pages.py:140 and test_waiting_member_pages.py:168 and :207. The «after
    the start» case (test_member_pages.py:175) stays as it is and still passes.
  - test_calendar.py:129–132 splits: the confirm page's calendar link is now a plain
    `button`, and the manage page's stays `secondary`.
  - The three CSS checks of Ruling 620.
  - Nothing else; the rest is new tests.
- **Ruling 625 — the rule's msgid is new.** The text with a cut-off gets the new
  msgid of Ruling 612, and the one without a cut-off is unchanged. The emails keep
  their «Please note:» wording.
- **Ruling 626 — what is left alone.**
  - The POST redirect to the sent page inherits the `#signup` fragment, which names
    nothing there. The confirmed cancel's redirect inherits `#deregister` likewise.
    Both are harmless, and there is no change.
  - The editor's preview never shows the summary: previews are GETs, and its `main`
    is inert.
  - The cross-document view transition cross-fades a failed POST's page. This is
    accepted if the browser check finds it calm.

### While building (Rulings 626a–)

- **Ruling 626a — too many attempts stays its own notice.** The summary lists the
  field errors and the people error only. The rate limit's «Too many attempts. Please
  try again later.» belongs to no field, so it keeps its alert notice at the top of the
  form, now after the summary. `SignupForm` splits its non-field errors by the people
  error's code (`no_people`): `people_errors()` under the steppers, `top_errors()` at
  the top, `summary()` for the list.
- **Ruling 626b — «Error: » also when the email could not be sent.** The send error
  is not in the summary (Ruling 598), but the page has failed all the same, so the
  title starts with «Error: » for it too.
- **Ruling 626c — `#people-error` is inside `.numbers`.** «Under `.numbers`» (Ruling
  615) is read as its last child, after the two steppers: the grid's gap spaces it
  from them and `.numbers`' own margin from the button, so it needs no CSS. Placed
  after `.numbers`, it would touch the button.
- **Ruling 626d — one more test changes.** test_fix_address.py pins the form's tag;
  it gains `action="#signup"`. Only that changes.
- **Ruling 626e — the question's markup.** The first step's heading and button stay
  as they were (`<h2>Deregister</h2>`, pinned), so `id="deregister"` goes on a plain
  `<section>` around them. The question is `<section class="card confirm-leave"
  id="deregister" aria-labelledby="deregister-heading">`, so it is named by its
  question. Each of its two actions sits in a `<p>`, which spaces them without CSS;
  «Yes, …» comes first, as in Ruling 603.
- **Ruling 626f — one title for both questions.** Leaving the waiting list also
  starts the title with «Deregister?» (Ruling 603 names one msgid; the German
  «Wirklich abmelden?» fits both). Only the exact value `confirm=1` confirms; any
  other value asks again.
- **Ruling 626g — «Saved» only on a GET.** The manage page's forms post to the page's
  own address, which still carries `?saved=1` after a save. So the notice shows only
  when the page is opened, never on a page that comes back from a POST (the question,
  a failed change); that also keeps it away from every `error` (Ruling 623). The msgid
  is «Saved: %(people)s», the people rendered in the view from the existing partial,
  and the notice carries the check icon, like every other notice.
- **Ruling 626h — the rule's test follows its copy.** test_reminders.py pinned the
  old rule on the session page («Deregistering less than 24 hours before the start»);
  it now checks the new sentence. Only that changes.
- **Ruling 626i — a failed change shows its error where the page lands.** The view's
  `error` for a change of numbers (not enough places, closed meanwhile) used to sit
  above the numbers section, so landing at `#numbers` would scroll it just out of view.
  It now shows at the top of the numbers form, as the form's own errors do, with the
  same markup (`role="alert"`, `data-error`). An error of «Sign up again» keeps its
  place at the top: the numbers section is not there then.
- **Ruling 626j — the sent page's session line is centred.** It is `p.title.centred`,
  under the centred heading.
- **Ruling 626k — focus comes back at `load` (completes 613).** In the browser check,
  Ruling 613's line focused the summary and the question, but once the page had loaded
  `document.activeElement` was `<body>`. A timeline showed why. Chromium's step that
  scrolls to the fragment (`#signup`, `#deregister`) runs after `DOMContentLoaded` and
  before `load`. The section it names cannot take focus, so the step moves focus to the
  page. It did so with and without the view transition and with reduced motion.
  - `steppers.js` gains a second line. At `load`, if focus is still on `<body>`, it goes
    back to the `[data-focus]` element.
  - If something else has focus by then (a tap in a field, a Tab), focus stays there.
  - The first line stays.
  - Checked in the browser with a slow stylesheet and a slow picture too.
  - The file is 2710 bytes, up from 2209; its pins are `< 4_000`. Node tests cover both
    cases, and one pins the two lines.
- **Ruling 626l — links in a bad notice take its colour.** axe found the summary's
  links too faint in dark mode: `--link` on `--bad-bg` (#3a201f).
  - `.notice-bad a { color: inherit; }` gives them the notice's own colour, about 7.4:1
    in dark mode and 6:1 in light. They stay underlined.
  - It is 34 bytes. site.css is 20064 bytes, up from 19920. With round 41's line it comes
    to about 20101, under the cap and the three checks of Ruling 620.
  - No other bad notice holds a link. Links in other notices keep `--link`.
- **Ruling 626m — «Saved» lands at its notice.** The numbers form posts to `#numbers`
  (Ruling 622). A redirect without a fragment of its own keeps the request's, so after a
  save the page opened at the numbers section. «Saved» was above it, out of view on a
  phone. The update now redirects to `?saved=1#saved`, and the notice has `id="saved"`.
- **Ruling 626n — «Sign up again» posts to the page's path.** After «Yes, deregister»
  the address ends in `#deregister` (Ruling 626).
  - The problem: the rejoin form had no `action`, so it posted to that address, and its
    redirect kept `#deregister` too. That fragment now names the first step's section,
    so the page opened scrolled down (343px at 390px wide), with the new status out of
    view.
  - The fix: the form's `action` is the manage path alone, so the page opens at the top.
  - It stays a plain POST with no question (Ruling 623).
- **Ruling 626o — what the browser check left alone.**
  - **The view transition.** A failed POST's page cross-fades in a quarter of a second,
    and only without reduced motion. Focus and the landing place are the same either
    way. It is calm, so it stays (Ruling 626).
  - **The label above a focused field.** A summary link focuses its field, and the
    browser scrolls the field to the top edge, so the field's label sits just above the
    screen. The field and its error line are in view, and a screen reader reads the
    label with the field. Scrolling the label in would cost CSS bytes for
    `scroll-margin-top` or a script, so it is left as it is.
