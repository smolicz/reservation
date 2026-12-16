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
