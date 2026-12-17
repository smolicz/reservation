# Round 89: the waiting list says so («Die Warteliste sagt es»)

Date: 2026-12-17. Rulings 4401–4412; builder check 4421… (§3); main session 4440…;
built 4460a… (§4).

## 1. Why

A full session is when a family is most anxious, and it is the one path whose pages tell it
least. Until the link in the email is opened, a sign-up that will land on the waiting list
looks like any other (critique 89, finding 1):

- the sent page is word for word the normal one («Ihre Anmeldung zählt, sobald Sie diesen
  Link geöffnet haben»);
- the email's subject is the normal one, its button reads «Anmeldung bestätigen», and the
  sentence about the waiting list sits under the button;
- the pending manage page shows the amber «Wartet auf Bestätigung» and a full-width «Zum
  Kalender hinzufügen».

A parent can leave believing they have a place, and even add it to the calendar. On a computer
the explanation of the full session sits about 1,000 px below the card where the family
decides.

The same path has four smaller gaps. Eleven sessions called «Waldnachmittag mit Feuerstelle»
send sent pages and emails that look identical (finding 10). The waiting-list confirm page's
only filled button invites the family to leave. The pending manage page asks for the link in
the email although its own address carries the same token (finding 11). The 404 page, where an
old manage link ends, offers no way back to a sign-up (finding 15).

The code agrees with the critique. A sign-up is not on the waiting list until it is confirmed:
`confirm_signup` puts a pending sign-up there only when the link is opened and the party does
not fit. Before that, «would wait» is a live fact about the party and the places left
(`services.would_wait`), and only the email uses it (`full_now`, messages.py:112). This round
says it everywhere the family looks before the click.

## 2. Rulings

- **4401 — The sent page learns it from a flag, and the flag changes only words.** When the
  sign-up form is accepted, the view works out whether the party typed would wait. It uses the
  rule of `would_wait`: the session has a maximum, the party is no bigger than the maximum, and
  it does not fit the places left now. The view does this before the honeypot branch and before
  `request_signup`, and adds `wait=1` to the sent page's address the way `answered=1` is added
  (`?answered=1&wait=1` when both apply).
  - **Why not derive it from the sign-up.** The sent page does not know the sign-up, and must
    not. Its token in the address would let anyone who types someone else's address confirm
    that sign-up. Looking the sign-up up by address would tell whether an address is signed up
    (Rulings 1624, 1666).
  - **Privacy.** The flag comes only from what was typed and the session's places, never from a
    stored sign-up. The redirect is therefore the same whether or not the address is known, and
    the same for the honeypot. A new helper, `services.party_would_wait(session, size)`, holds
    the rule, and `would_wait` keeps its own exclusion of the sign-up itself. An address already
    signed up gets the manage-link email, as today. The page's words may then be as
    approximate for that address as today's «zählt, sobald Sie diesen Link geöffnet haben»
    already is. This is the price of a page that cannot tell the two apart.
  - **Forgery.** `signup_sent` honours the flag only while the session takes sign-ups
    (`is_open`) and has a maximum, because only such a session can have a waiting list. A forged
    `wait=1` can then only show the waiting-list wording of 4402 to the person who typed it. The
    flag never changes a link, a form, a token, a status, an email or the page's title.
- **4402 — What the sent page says.**
  - **Every sent page** gains one line under the title link, for finding 10: the short weekday,
    the date and the time range, «Do, 24. Dezember 2026 · 14:00–17:00». It is built from
    `date:"D"`, `DATE_FORMAT`, the `·&nbsp;` of Ruling 2930 and `time_range`, so it needs no new
    message.
  - **With the flag:**
    - under that line, centred, the violet chip `chip chip-wait` «Warteliste» (existing message
      "Waiting list"; it keeps the chip's current icon until round 90);
    - step 2 reads «Tippen Sie auf den Link darin, um auf die Warteliste zu kommen. Wird ein
      Platz frei, erhalten Sie ihn automatisch und wir schicken Ihnen eine E-Mail.» With a
      payment module that does not move people up, the second sentence is «Wird ein Platz frei,
      meldet sich der Verein bei Ihnen.» (`moves_up`, as `_waiting_number.html` chooses).
  - The rest of the page is unchanged: hero, heading, sent-to lines, step 1, the «answered» hint
    and «Zurück zum Anlass».
- **4403 — The confirmation email of a sign-up that would wait.** This applies when `full_now`
  is true.
  - **Subject:** «Warteliste – bitte bestätigen Sie Ihre Anmeldung: {title}».
  - **HTML part:** after «Hallo …», the existing sentence «Der Anlass ist im Moment ausgebucht.
    Wenn Sie bestätigen, kommen Sie auf die Warteliste.» comes first. Then come the lead-in
    «Bitte bestätigen Sie Ihre Anmeldung, indem Sie diesen Link öffnen:» and the button, now
    labelled «Auf die Warteliste setzen». That is the label the full session's form button
    already has (existing message "Join the waiting list"). The facts, the manage link and the
    footer follow as today.
  - **Text part:** in the same order, so the sentence comes before the link (test_waiting_list's
    order assertion turns round).
  - A sign-up that fits gets today's email byte for byte, except for 4404.
- **4404 — The subject names the date only when the title repeats.** Another session may have
  exactly the same title, not have ended and not be called off (one EXISTS query when the
  email is built). In that case the confirmation subject's title is followed by «, » and the
  chip date: «Bitte bestätigen Sie Ihre Anmeldung: Waldnachmittag mit Feuerstelle, Do 24.12.»
  (`chip_date`, with the year when it is not this year's, Ruling 2926). Otherwise the subject
  stays as it is. The reasons:
  - **Threading.** Mail apps group mails with the same subject into one conversation. Two
    dates of a series would share one thread, with the older link folded under the newer.
    That is the one case where a family confirms one date and misses the other. With the date,
    each date gets its own thread. The same date sent twice (the form sent again) still shares
    one thread, as it should.
  - **A unique title needs no date.** It already tells the mails apart, and the preheader
    already shows the date beside the subject in the inbox. On a phone a longer subject only
    pushes the title's end out of view.
  - **Tests.** The pinned subject (test_email_html's `GOLDEN`) and the confirmation emails' HTML
    snapshots (test_heading_font's `EMAIL_SNAPSHOTS`, which include `<title>`) use one session
    with a unique title. They stay valid and now also prove the rule's other branch.
  - **Scope.** Only the confirmation email changes this round. The manage-link, reminder and
    other subjects keep theirs; the same helper can serve them later.
- **4405 — The pending manage page says «Warteliste».** This applies while the page can be
  changed (`editable`).
  - **A pending sign-up that would wait** shows the violet chip `chip status-waiting`
    «Warteliste · noch nicht bestätigt» instead of the amber «Wartet auf Bestätigung». Under it
    is the email's sentence «Der Anlass ist im Moment ausgebucht. Wenn Sie bestätigen, kommen
    Sie auf die Warteliste.»
  - **«Zum Kalender hinzufügen» shows only for a confirmed sign-up**, not for every pending one
    (the critique asked only for waiting-list sign-ups). A pending sign-up has no place yet.
    Adding it to the calendar before confirming is how a family forgets to confirm, and the
    confirm page offers the calendar as its main action a moment later (Ruling 611).
- **4406 — Confirm from the manage page, by a form, never a link.**
  - **How confirming works today.** `/c/<token>/` confirms on GET (`@require_safe`). A mail
    scanner may open it first; Ruling 2821 already allows for that, since the link went only to
    that mailbox.
  - **The manage address proves the same.** With the built-in `EmailLinkIdentity`, `resolve`
    looks the token up as `Signup.token`, so the manage address `/m/<token>/` carries the
    confirmation token itself and reaches only the same mailbox. A button there adds no power
    over what the address already allows.
  - **It must not be a link.** A page that offers a GET link to `/c/` invites link prefetchers
    (a browser's speculative loading, scanners that crawl the landing page) to confirm.
  - **The button.** The pending card gets a form `method="post"` to the manage address. It holds
    `{% csrf_token %}` and a main button `name="action" value="confirm"`, labelled as the email's
    button: «Anmeldung bestätigen», or «Auf die Warteliste setzen» when the sign-up would wait.
    One action keeps one name, so «Jetzt bestätigen» is not used. Above the button, a pending
    sign-up that fits reads «Ihre Anmeldung zählt, sobald Sie sie bestätigt haben.»; one that
    would wait reads the 4405 sentence. The form sits inside the card, under the status lines,
    as wide as the card. The button is a main button of at least 3.25rem
    (52 px) and follows the club's button style as a main action (Rulings 3902–3903).
  - **What the manage view does.** On `action=confirm` it answers with a 303 to
    `/c/<token>/`. The one confirmation path then runs: checkout first, the waiting list, the
    celebration. The confirm view does not change.
  - **When the button is offered.** Only when all of these hold:
    - the sign-up is pending;
    - the session is open;
    - the identity backend declares `manage_link_confirms = True`. This is a new class
      attribute: False on `IdentityBackend`, True on `EmailLinkIdentity` (read with
      `getattr(..., False)` so older modules count as False; docs/modules.md documents it);
    - no payment module takes payment online (`moves_up_automatically()`). A checkout returns
      the family to this very page. A button there would invite a second checkout before the
      first one's confirmation arrives.

    In every other case the page keeps today's sentence «Noch nicht bestätigt. Bitte öffnen Sie
    den Bestätigungslink in der E-Mail, die wir Ihnen geschickt haben.» (after the 4405 sentence
    when the sign-up would wait).
  - **The view checks the same conditions.** A POST that fails them (a stale tab, a confirmed
    sign-up, a custom backend) only comes back to the manage page, as an unknown action does
    today.
  - **Never on GET.** GET and HEAD of `/m/` never confirm, whatever the query string says. The
    manage page contains no `/c/` address.
- **4407 — «Meine Anmeldungen» says it too.** In the «My sign-ups» email, a pending sign-up that
  would wait shows the state line «Warteliste · noch nicht bestätigt» and the button «Auf die
  Warteliste setzen» (`messages._entry`). It costs one SUM query per pending entry, with at most
  30 entries. Other entries are unchanged.
- **4408 — A full session explains itself inside its card, at every width.**
  - The notice «Dieser Anlass ist ausgebucht. Tragen Sie sich auf der Warteliste ein: …» (both
    `moves_up` variants) leaves `.before-signup`. It becomes a plain paragraph right under the
    card's heading «Warteliste», with no notice box or icon inside the card.
  - The critique asked for this only in two columns. One markup path is simpler, and it serves
    the phone better: a tap on the sign-up bar lands on `#signup`, and today it skips the
    notice, which sits above the card. Before the card the phone still has «7 von 7 Plätzen
    belegt» and the bar's «Auf die Warteliste setzen».
  - No CSS changes: `main`'s children are the same, so the two-column grid (Ruling 3421) is
    untouched.
- **4409 — The waiting-list confirm page offers an alternative first.** In the `waiting` outcome
  the main button is «Weitere Anlässe ansehen» to the home page (existing message "See other
  sessions"). «Ändern oder von der Warteliste abmelden» becomes `button secondary`, after it.
  The hint «Den gleichen Link finden Sie in der E-Mail …» follows the manage link as today.
  The other outcomes are unchanged.
- **4410 — The 404 page leads back to a sign-up.** Under «Kommende Anlässe ansehen» (still the
  main button) comes a second paragraph with `button secondary` «Meine Anmeldungen» (`/my/`,
  existing message "My sign-ups"). The most common dead link a family follows is an old manage
  or confirmation link. The page stays the same for every 404, so it says nothing about what
  the address was.
- **4411 — The words.** English is written with `# Translators:` comments. The German is the
  main session's (it writes the .po). `tests/test_german_round89.py` is marked xfail («German
  written by the main session»). New messages:

  | English | German |
  |---|---|
  | Waiting list – please confirm your sign-up: %(title)s | Warteliste – bitte bestätigen Sie Ihre Anmeldung: %(title)s |
  | %(title)s, %(date)s (context «email subject»: the title with its short date) | %(title)s, %(date)s |
  | Tap the link in it to join the waiting list. If a place becomes free, you get it automatically and we email you. | Tippen Sie auf den Link darin, um auf die Warteliste zu kommen. Wird ein Platz frei, erhalten Sie ihn automatisch und wir schicken Ihnen eine E-Mail. |
  | Tap the link in it to join the waiting list. If a place becomes free, the club will contact you. | Tippen Sie auf den Link darin, um auf die Warteliste zu kommen. Wird ein Platz frei, meldet sich der Verein bei Ihnen. |
  | Waiting list · not confirmed yet | Warteliste · noch nicht bestätigt |
  | Your sign-up counts once you have confirmed it. | Ihre Anmeldung zählt, sobald Sie sie bestätigt haben. |

  The dot keeps a no-break space after it (Ruling 2930). Reused as they are: "Waiting list",
  "Join the waiting list", "Confirm sign-up", "The session is full at the moment. When you
  confirm, you are put on the waiting list.", both "This session is full. Put your name on the
  waiting list: …", "Not confirmed yet. Please open the confirmation link in the email we sent
  you.", "See other sessions", "Change or leave the waiting list", "My sign-ups". The subject is
  built in its template inside the language override. No translatable text goes into an
  f-string (makemessages cannot see it).
- **4412 — What stays the same, and how the tests prove it.**
  - **Nothing of the look changes.** There is no look setting, migration, CSS, script or
    icon. `LOOK`, look codes, styles, plans, «Compare», thumbnails and «Try a new look» are
    untouched. site.css and every small sheet keep their bytes and caps.
  - **Home pages and open session pages.** No line they render changes. The pins in
    test_card_style (`PAGES_BEFORE`) and test_dates_on_one_card (`PAGES_BEFORE_ROUND_63`) hold
    with no new helper; their session pages are open, not full.
  - **The confirmation email of a sign-up that fits**, with a unique title, keeps `GOLDEN` and
    `EMAIL_SNAPSHOTS`.
  - **The confirm page.** test_moment_of_joy's old-template test keeps the confirmed, full and
    closed outcomes byte for byte. The waiting outcome gains `before_round_89`, which swaps the
    two buttons back, each found exactly once.
  - **The manage pages of confirmed, waiting and cancelled sign-ups.** A new test renders them
    with round 88's manage.html, kept as a string with its git blob id checked as
    test_moment_of_joy does, and with the new one. They are byte for byte the same apart from
    the CSRF token.
  - **The sent page** changes for everyone by its date line. The test renders round 88's
    template the same way and finds exactly that line added, and with the flag the chip and
    step 2's words.
  - **The 404** changes by one paragraph.
  - **Tests that move on purpose:**
    - test_waiting_list.py:377 (the sentence before the link);
    - the full-session redirects in test_waiting_member_pages.py:87 and the other files that
      assert `r.url == reverse("signup_sent", …)` for a full session (they gain `?wait=1`);
    - test_button_style.py:793 (the confirm page's main buttons: «Weitere Anlässe ansehen»
      joins, the manage link becomes secondary; the manage page's confirm button joins the
      list).
  - **New tests** in `tests/test_waiting_list_says_so.py`:
    - **The flag (4401):** a full session, a party that does not fit while places are left, a
      party bigger than the maximum (no flag), an unlimited session; a known and an unknown
      address and the honeypot give the same redirect; a forged `wait=1` on an unlimited,
      started or called-off session shows the normal page.
    - **The sent page (4402):** the date line on every sent page; the chip and the two step-2
      variants with the flag.
    - **The email (4403, 4404):** the subject, the order and the button; the dated subject with
      a coming twin, and not with a past or called-off twin; the year when the date is in
      another year.
    - **The manage page (4405, 4406):** the chip and the sentence; no calendar while pending;
      the form, its CSRF token and its 303 to `/c/`; and these cases:
      - GET and HEAD with `?action=confirm` leave the sign-up pending;
      - a POST without a token is refused with 403 (`enforce_csrf_checks`) and the sign-up
        stays pending;
      - no `/c/` address on the page;
      - no button and no effect with a backend lacking the attribute, with online payments,
        on a started session, and for a confirmed sign-up.
    - **The rest (4407–4410):** the «My sign-ups» entry, the card paragraph's place, the confirm
      page's two buttons, the 404's link.

## 3. Builder check (Rulings 4421–4439) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read against `/tmp/claude-0/s/869182837240/scratchpad/wt/integ` (commit f0801e8, which is round 85's head:
rounds 86–88 are **not** in that checkout, so nothing about their helpers or hashes was verified; the
drafts of 86–88 name none of the files this round touches). Measurements and mock-ups: this folder
(`chip.html`, `chip-*.png`) and `../bc90/` (a copy of the tree on port 8747, stopped; nothing in the checkout
was changed). These rulings bind over the draft where they differ.

**4421 — What was checked and found true.** File, function and line claims hold: `services.would_wait`,
`moves_up_automatically`, `messages.build_message` (the `full_now` line is 112), `views.session_detail` /
`signup_sent` / `manage`, `confirm_signup`, the identity base class and `EmailLinkIdentity`, the line numbers
test_waiting_list.py:377, test_waiting_member_pages.py:87 and test_button_style.py:793, and every reused
message (their German is in the .po: «Anmeldung bestätigen», «Auf die Warteliste setzen», «Weitere Anlässe
ansehen», «Meine Anmeldungen», «Ändern oder von der Warteliste abmelden», the full-session sentence in both
variants, «Der Anlass ist im Moment ausgebucht. Wenn Sie bestätigen, kommen Sie auf die Warteliste.»). The
pinned pages (`PAGES_BEFORE`, `PAGES_BEFORE_ROUND_63`, test_motion's `PAGES_NONE`) are all **open** sessions
with room, so round 89 moves none of them (see 4435). `.title` is already a `<p>`; the `GOLDEN` / `EMAIL_SNAPSHOTS`
sessions have unique titles.

**4422 — (Q2) The flag carries the party size and the sent page recomputes it.** Replace `wait=1` by
`wait=<adults+children>` (`?answered=1&wait=3` when both). `session_detail` computes
`size = adults + children` from the cleaned form, and adds `&wait={size}` when
`services.party_would_wait(session, size)` is true, before the honeypot branch and before `request_signup`
(same redirect for known address, unknown address and honeypot, as the draft wants; `again.url == new.url == caught.url`
in test_family_review keeps holding). `signup_sent` does **not** trust the flag: it parses `wait` only if
it is 1–3 ASCII digits, and shows the waiting wording only when `session.is_open()` and
`services.party_would_wait(session, int(wait))` is true *now*. One SUM query, no sign-up read, no address
lookup. Consequences, all wanted: a forged `?wait=1` on a session with room (or no maximum, started, called off)
shows the normal page; `?wait=abc`, `?wait=0`, `?wait=99999` are ignored; a reload after someone left and the
party fits shows the normal page (which is then true: confirming gives a place). `services.party_would_wait(session, size, exclude=None)`
holds the rule (`max_people` set, `size <= max_people`, `size > places_left(exclude)`); `would_wait(signup)` calls it
with `exclude=signup`, so existing behaviour and `test_confirmation_email_mentions_the_waiting_list_only_when_the_party_does_not_fit` hold.

**4423 — The sent page's chip is a fact about the session, not about the person.** A family that is already
confirmed and types the form again on a full session (a lost link, the commonest reason to type it again)
gets the *manage-link* email, but the flag is the same for everyone (privacy, 4422), so a chip «Warteliste» would
call their confirmed place a waiting-list entry. Therefore: the chip is the **existing** «Ausgebucht,
Warteliste offen» (message "Full, waiting list open", markup `<span class="chip chip-wait">` + the clock icon until round 90
swaps it), inside `<p class="centred">` under the date line; no new message «Warteliste» is needed. Step 2 is
the draft's directive sentence (two variants by `moves_up`). Add one hint under the steps, only with the flag and
only when `answered` is not shown (that hint already begins «Schon angemeldet?»): English "Already signed up? Then the
link in the email takes you to your sign-up." German «Schon angemeldet? Dann führt Sie der Link in der E-Mail zu
Ihrer Anmeldung.» (`<p class="hint">`). The page's title, link, form and token are unchanged.

**4424 — The date line, on every sent page.** `<p class="hint centred">{{ session.starts_at|date:"D" }}, {{ session.starts_at|date:"DATE_FORMAT" }} ·&nbsp;{{ session.starts_at|time_range:session.ends_at }}</p>`
directly after the `p.title` link and before the hidden `.sent-to` block. No new message, no CSS (`.hint` and `.centred`
exist; site.css is SHA-pinned). The existing tests that read the sent page keep passing (they match
`</h1>\s*<p class="title centred">…</p>`, `html.index('class="sent-to') < html.index('class="steps card"')`, and the
title link). A 60-character title is unaffected (the line is separate).

**4425 — Subject (4403, 4404): build the title in Python, no new message for the comma.** In `build_message`, only for
`CONFIRM`, inside the `translation.override(settings.LANGUAGE_CODE)` block (the email is always in the installation
language and `chip_date` uses `pgettext`): `context["subject_title"] = session.title` or, when
`Session.objects.filter(title=session.title, cancelled_at__isnull=True, ends_at__gt=now).exclude(pk=session.pk).exists()`,
`f"{session.title}, {chip_date(timezone.localtime(session.starts_at))}"` (call the filter function from
`signups.templatetags.daywords`; it needs a local time when called from Python). The comma and space are
punctuation, so nothing translatable is in the f-string, and the draft's message
`%(title)s, %(date)s` (context «email subject») is **dropped**. confirm_subject.txt:
`{% if full_now %}…Waiting list – please confirm your sign-up: {{ subject_title }}{% else %}…Please confirm your sign-up: {{ subject_title }}{% endif %}`,
both `blocktranslate with title=subject_title` (the subject template keeps `autoescape off`; `render_html_email`
already joins the lines). `subject_title` is missing when the editor's previews call `render_html_email` directly: use
`{% blocktranslate with title=subject_title|default:session.title %}` so they fall back to the title. Accepted limitation: two
same-title sessions on the same day give the same subject; do not add the time.
`GOLDEN`, `EMAIL_SNAPSHOTS` and test_reach_the_club's snapshots stay valid (one session each). Existing
test_modules checks on the subject still pass.

**4426 — The two bodies.** As the draft says: with `full_now`, the existing sentence comes first, then
«Bitte bestätigen Sie Ihre Anmeldung, indem Sie diesen Link öffnen:», then the button labelled with the existing
message "Join the waiting list" (`{% translate "Join the waiting list" as label %}` in place of "Confirm sign-up");
the text part in the same order. Without `full_now` both parts are byte for byte as today (so `GOLDEN` holds). Only
`test_confirmation_email_mentions_the_waiting_list_only_when_the_party_does_not_fit`'s last line changes
(`body.index(FULL_LINE) < body.index(f"/c/{waits.token}/")`).

**4427 — (Q1) What gates «Anmeldung bestätigen» on the manage page, and why.** The button shows only when **all**
hold: (a) `signup.status == PENDING`; (b) `session.is_open(now)` (`editable`); (c)
`getattr(get_identity(), "manage_link_confirms", False)`; (d) `services.moves_up_automatically()` (pay on
arrival; no checkout step). Reasons, in the code's own terms: `manage` looks the sign-up up by
`Signup.token` **directly**, never through the identity backend, while `/c/<token>/` resolves through
`get_identity().resolve`. Only the built-in `EmailLinkIdentity` guarantees that the two tokens are the same
secret, so the page may offer to confirm only when the backend says so; a custom backend (profiles, a member
list) gets no button and its pending page keeps today's sentence. That is the reason for the attribute: not a
"new identity setting" for its own sake. `IdentityBackend.manage_link_confirms = False`, `EmailLinkIdentity.manage_link_confirms = True`
(subclasses inherit it; docs/modules.md says a subclass that overrides `resolve` to use another token must set it back to
False). (d) is not "online payment" as such: `confirm` calls `checkout_url` first, so with a payment module the
button would lead to a payment page under the label «Anmeldung bestätigen», and the checkout returns to this very
page before the module has confirmed, where a second click would start a second checkout. The flag
`moves_up_waiting_list` is the only declared property of a module, so it is the gate. In every other case the page
keeps today's sentence «Noch nicht bestätigt. Bitte öffnen Sie den Bestätigungslink in der E-Mail, die wir Ihnen
geschickt haben.»

**4428 — (Q1) How the manage view behaves.**
- GET and HEAD never read `action`; the code path is inside `if request.method == "POST" and session.is_open()`,
  so a query string `?action=confirm` does nothing (test it with both methods and that the status stays `pending`).
  The page contains no `/c/` address at all (a test greps for `/c/`); the only way is the form.
- POST needs the CSRF token like every other manage form (`{% csrf_token %}` in the form; the settings keep
  `CsrfViewMiddleware`); without it the existing `csrf_failure` page answers 403 and the sign-up stays pending (test with
  `Client(enforce_csrf_checks=True)`).
- A wrong token is a 404 on `/m/<token>/` exactly as on `/c/<token>/` (`get_object_or_404` before anything else).
  Tokens in this app do not expire; the "stale" cases are a cancelled or confirmed sign-up and a closed session, all
  of which fail (a)/(b) and fall through to the page or the usual redirect, as an unknown action does today.
- `action == "confirm"` and the gate holds: answer with `HttpResponseRedirect(reverse("confirm", args=[signup.token]))`
  with `status_code = 303` (build it by hand as `_see_my_sent` does; `redirect()` gives 302). Nothing else
  happens in the manage view, so the **one** confirmation path runs: checkout, then `confirm_signup(waiting_list=True)`.
  A session that filled up since the page was drawn therefore puts the person on the waiting list exactly as the
  email link would, and they see the waiting outcome page. A second click after confirming is a no-op redirect back to
  the manage page (gate (a) fails).
- When `confirming` (the question before deregistering is on screen) the confirm form is **not** drawn: two
  opposite actions in one card is wrong.
- `would_wait` for the 4405 chip and sentence is computed only for `PENDING` and `editable` (one SUM query; none for
  other pages), by `services.would_wait(signup)`.

**4429 — (Q3) «Zum Kalender hinzufügen» is hidden only for a pending sign-up that would wait.** The draft's rule
`status == "confirmed"` is wrong on two counts. (1) Its reason («adding it to the calendar before confirming is how a
family forgets to confirm») does not hold: the session page offers the same calendar link to everyone, signed up or
not, and the critique asked only to leave it out for the **waiting-list** sign-up. (2) The earlier rounds decided
only this: c75224e removed it for `waiting` («they do not have a place yet», spec 2026-12-16 waiting list);
Ruling 611 made the calendar the *confirm* page's main action and left the manage page's one secondary. No test
asserts a calendar link on a pending manage page (test_calendar.py:100–116 and test_saved_titles_links use
confirmed sign-ups, test_calendar.py:93 is the confirm page). So: condition
`not session.is_cancelled and signup.status != "cancelled" and signup.status != "waiting" and not (signup.status == "pending" and would_wait)`.
A pending page that fits keeps its calendar button byte for byte (apart from the new sentence and form).

**4430 — The manage page's words and the chip's wrap.** The chip's message is
"Waiting list · not confirmed yet" / «Warteliste · noch nicht bestätigt» with ordinary spaces. Ruling 2930's no-break
space is a template device (`·&nbsp;`) and no msgid in the catalogue carries one; do not put U+00A0 in a msgid.
Measured with the real sheets (`chip-320-16.png`): at 320 px (and at 390 in Larger text) the chip wraps to two lines
(53 px), inside its rounded border, as «Wartet auf Bestätigung» already does in Larger text; that is accepted.
Markup: `<span class="chip status-waiting">{icon}…</span>` for the would-wait pending sign-up (the same class as the
waiting entry, so no CSS), then `<p>` with the sentence «Der Anlass ist im Moment ausgebucht. Wenn Sie bestätigen,
kommen Sie auf die Warteliste.» (the existing message), then, when the button is offered, the form; else today's
sentence. A pending sign-up that fits: today's amber chip, `<p>` «Ihre Anmeldung zählt, sobald Sie sie bestätigt
haben.», the form. The form sits **after** `.status` inside the card: `<form method="post" action="{% url 'manage' signup.token %}">{% csrf_token %}<button type="submit" name="action" value="confirm">…</button></form>`.
`button` is already full width with `min-height:3.25rem` (site.css:196–200), so no CSS. The label is
`{% translate "Join the waiting list" %}` when would-wait, else `{% translate "Confirm sign-up" %}` (both exist; one
action keeps one name, so «Jetzt bestätigen» is not used).

**4431 — «Meine Anmeldungen» (4407).** `messages._entry`: import `would_wait` locally as `build_message` does; a pending
entry that would wait gets state "Waiting list · not confirmed yet" and label "Join the waiting list", its link stays
`urls.confirm`. Existing GOLDEN_TEXT in test_my_signups_email is unaffected (its pending session has no maximum, so
`would_wait` runs no SUM). Add one SUM query per pending entry to the docstring and to the query-count test if there is
one (test_my_signups_query counts nothing of this).

**4432 — The full session's explanation inside the card (4408), and the test the draft missed.** Move the `{% if moves_up %}`
sentence pair to `#signup`, right after the `<h2>` (state `full` only), as a plain `<p>` with no class and no icon;
remove the `<p class="notice">` from the wrapper. Because the wrapper no longer holds it,
`tests/test_within_reach.py::test_the_wrapper_holds_the_capacity_and_the_full_notice_and_ends_above_the_form`
(line 355) breaks and must be rewritten: the wrapper holds the capacity block and ends with the bar, the sentence is
**not** in the wrapper and is inside `#signup` after the heading. Also update test_waiting_member_pages.py:62
(`"Put your name…" in html` still true; add that it sits inside the card). The German test
test_german_round5.py:38 still holds. No CSS change (verified against session-columns.css: `main`'s children are the same).

**4433 — The confirm page, the 404 (4409, 4410).** In confirm_result.html's waiting branch put
`<p><a class="button" href="{% url 'home' %}">{% translate "See other sessions" %}</a></p>` first, then
`<p><a class="button secondary" href="{{ manage_path }}">…</a></p>`, then the hint. test_button_style.py:793's `primary` dict for
`signups/confirm_result.html` must lose `'<a class="button" href="{{ manage_path }}">'` (it now exists only as
`button secondary` in both branches) and gain `'<a class="button" href="{% url \'home\' %}">'`; for `signups/manage.html` add
`'<button type="submit" name="action" value="confirm">'`. 404.html: a second `<p class="centred"><a class="button secondary" href="{% url 'my_signups' %}">{% translate "My sign-ups" %}</a></p>`
after the first; test_error_pages.py:32's regex (`<a class="button" href="/">`) still matches. The 404 serves unknown
admin URLs too (test_unknown_admin_url_is_friendly): accepted, it already says «Kommende Anlässe ansehen».

**4434 — The words (4411), as ruled.** New messages: "Waiting list – please confirm your sign-up: %(title)s"; the two
step-2 sentences; "Waiting list · not confirmed yet"; "Your sign-up counts once you have confirmed it."; the
4423 hint. **Dropped:** `%(title)s, %(date)s` and the sent page's «Warteliste» chip. Everything else is reused as the draft
lists. German is the main session's; `tests/test_german_round89.py` is xfail («German written by the main session») and
the builder recompiles `locale/de/LC_MESSAGES/django.mo` (the .mo is committed) after the .po is in.

**4435 — (Q6) Pins: none moves.** `PAGES_BEFORE` (test_card_style), `PAGES_BEFORE_ROUND_63` (test_dates_on_one_card) and
test_motion's `PAGES_NONE` are home pages, an editor preview of the home page and the **open** session pages `cardstyle01`
(max 10, no sign-ups) and `r1964forest1` (12 places, 4 taken): none is full, no sent, manage, confirm or 404
page is hashed, and nothing in 4408 touches an open page. `GOLDEN`, `EMAIL_SNAPSHOTS` (test_heading_font, all three
fonts) and test_reach_the_club's snapshots hold (a fitting sign-up with a unique title is byte for byte as before). The only
byte-for-byte comparison that moves is test_moment_of_joy's old confirm template for the **waiting** outcome: add
`before_round_89(html)` (swap the two buttons back, each found exactly once, `assert html.count(...) == 1`) and apply it to the new
page in `test_without_the_celebration_the_page_is_byte_for_byte_as_before[waiting]` and
`test_with_the_setting_on_the_other_outcomes_are_as_before[waiting]`; confirmed, full and closed stay exact. The new test of
round 88's manage.html (kept as a string with its git blob id) covers confirmed, waiting and cancelled
pages; its fixture must not use a pending sign-up (those change on purpose). A session page of a full session changes
(4408), a sent page changes for **every** session (the date line), the 404 changes for every address, a pending manage page
changes (sentence, form), the waiting confirm page changes (buttons). The checkout I read has none of the round 86–88
helpers: chain new helpers newest first when they exist (`before_round_89` applies to the page as served now, before
round 88's).

**4436 — Security and prefetchers.** `/c/<token>/` already confirms on GET (Ruling 2821); the new button adds no
power (same secret) and no GET path: a prefetcher that loads the manage page confirms nothing (its HTML holds no link
to `/c/`; a `<form action>` is never prefetched), the 303 follows only a POST with a valid CSRF token. The flag
(4422) cannot be used to learn whether an address is signed up and shows no personal data. Cache: unchanged; a manage page
is already `private` only when it holds an answer, and a pending page's CSRF token is per cookie. Emails: the subject and
both parts are covered by 4425/4426; the HTML snapshots and the text part both change only with `full_now` or a twin.

**4437 — Order of work (changes the draft's task order only where marked).** 1. `party_would_wait` + the redirect + the sent
page (4422–4424) with the date line; 2. the email (4425, 4426); 3. «My sign-ups»; 4. manage (4427–4430) with the backend attribute
and docs/modules.md; 5. the full card, the confirm page and the 404 (4432, 4433) **including the test_within_reach rewrite**; 6. words;
7. full suite. Use `HttpResponseRedirect` for the 303, `services.party_would_wait` for the sent page, and keep the 4423 hint out of
pages without the flag.

**4438 — Risks to watch while building.** (a) The date line changes every sent page: any test comparing the sent page of two sessions or
one page before/after must mask nothing new (test_family_review compares `again` and `new` for the *same* session). (b) `subject_title`
adds one EXISTS to every confirmation email; `test_confirm_message_states_the_cancellation_rule` and any query-count test of
sign-up (test_family_review, test_ratelimit) must absorb it, and `test_emails_know_whether_people_move_up` inspects the contexts passed to
`render_to_string`: add `subject_title` only for CONFIRM, as `full_now`. (c) Django templates: `{% blocktranslate %}` takes `with`
`asvar`/`context` in any order; the subject needs neither. (d) A GET to `/m/<token>/?action=confirm` must not even *read* it.

**4439 — Things deliberately not done.** No new look setting, migration, CSS, script or icon in this round; no change to the
confirm view; no confirm button on the sent page; no dated subject for other emails; no time in the dated subject; no
calendar change beyond 4429; no forged-flag rate limit (the flag is recomputed, there is nothing to abuse).

---

### Every existing test to update (round 89)

- `tests/test_waiting_list.py::test_confirmation_email_mentions_the_waiting_list_only_when_the_party_does_not_fit` (line 377: sentence before the link).
- `tests/test_waiting_member_pages.py::test_full_session_form_posts_a_signup` (line 87: `r.url == reverse("signup_sent", …) + "?wait=2"`; FORM is 1 adult + 1 child on a 2-place session with 2 taken). Also `test_full_session_page_offers_the_waiting_list` (line 62: add that the sentence is inside `#signup`).
- `tests/test_within_reach.py::test_the_wrapper_holds_the_capacity_and_the_full_notice_and_ends_above_the_form` (line 355: rewrite as 4432; rename it).
- `tests/test_button_style.py::test_the_main_buttons_are_the_ones_the_sheet_names` (line 793, 4433).
- `tests/test_moment_of_joy.py::test_without_the_celebration_the_page_is_byte_for_byte_as_before[waiting]`, `::test_with_the_setting_on_the_other_outcomes_are_as_before[waiting]` (add `before_round_89`).
- Possibly, found by the full suite, not by grep: any other test that posts the form to a **full** session and asserts the redirect (grep found only the one above), and any test that asserts the manage page's pending sentence (none found).

Tests that look affected but are **not** (checked): test_error_pages.py:32 (regex still matches), test_fix_address.py, test_saved_titles_links.py:171–179, test_small_things.py:362, test_german_round26.py:32, test_german_round60.py:93 (sent page structure kept), test_family_review.py (`again.url == new.url == caught.url` holds; the sessions have room), test_design.py:107, test_calendar.py, test_my_signups_email.py (GOLDEN, pending entry has no maximum), test_email_html.py GOLDEN, test_heading_font EMAIL_SNAPSHOTS.

### What the main session decided

- **4440 — the builder check stands.** Rulings 4421–4439 are accepted in full: the confirm
  button's gate (4406 as narrowed), `?wait=` carrying the party size and recomputed on the sent
  page, the calendar link hidden only for a pending sign-up that would wait, the subject's date
  built in Python.
- **4441 — order.** Round 89 is built after round 88 and before round 90. Rounds 86–88 add no
  family-page markup that round 89 changes; where a line number in §2 or §3 differs after them,
  the builder follows the code.
- **4442 — the date line everywhere it helps.** The sent page's date line uses the same short
  date as the subject, so a family that signed up for two dates of a series sees which is which
  on the page and in the inbox alike.

## 4. What the builder decided (Rulings 4460a…)

Built on bea9c12 (rounds 84 and 85; rounds 86–88 not in the tree, Ruling 4441). §3 and 4440–4442
were followed; where they left a choice, or where building found something they did not foresee:

- **4460a — The date line is the subject's short date (4442 over 4424).** `<p class="hint centred">`
  with `chip_date`, `·&nbsp;` and `time_range`: «Do 24.12. · 14:00–17:00», with the year when the
  date is in another year («Sa 1.1.2028 · …»), the same words as a dated subject. It sits right after
  the title, before the hidden `.sent-to` block; on every sent page, flag or not. No new message.
- **4460b — The flag's form.** `?wait=<size>` after `answered=1` (`?answered=1&wait=3`). The sent page
  takes it only when it is one to three ASCII digits (`[0-9]{1,3}`, `fullmatch`: «abc», «0», «-1»,
  «1.5», «1000», «99999», «٢» and «2 » are all ignored) and `party_would_wait` still holds on an open
  session; `moves_up` joins the context only then. `party_would_wait(session, size, exclude=None)`
  returns False without a query when there is no maximum; `would_wait(signup)` calls it with
  `exclude=signup`, so its behaviour and queries are unchanged.
- **4460c — Step 2 and the hint, without moving a byte of the page without the flag.** Each step-2
  variant is its own `<li>` inside one `{% if %}` that starts right after step 1, so the page without
  the flag differs from the one before only by the date line, and the waiting variants carry their
  `# Translators:` comments at the end of the line before (makemessages ignores one that is not last
  on its line). The 4423 hint is an `{% elif waiting %}` of the answer's hint, so the two never show
  together.
- **4460d — The confirm button's space, without CSS.** Seen in Chromium: `.status p` has no margin and
  no rule spaces a form after `.status`, so the button touched the sentence above it (0 px, measured at
  390 and 1280 px). The form holds the CSRF token in an empty `<p>`: its 1rem bottom margin collapses
  through it and becomes the space above the button (16 px measured), and the button stays as wide as
  the card (314 of 358 px at 390). Markup otherwise as 4430: `<form method="post"
  action="/m/<token>/"><p><input type="hidden" …></p><button type="submit" name="action"
  value="confirm">…</button></form>`, after `.status`, inside the card.
- **4460e — Which sentence the pending card shows.** `confirm_here` = pending, open, the backend's
  attribute, `moves_up_automatically()`, and not `confirming`. With it: a sign-up that fits reads
  «Your sign-up counts once you have confirmed it.», one that would wait reads only the 4405
  sentence; without it (another backend, online payments, the question before deregistering on
  screen) the card keeps today's «Not confirmed yet …», after the 4405 sentence when the sign-up
  would wait. A pending page that can no longer be changed is exactly as before (amber chip, today's
  sentence, no SUM).
- **4460f — The view's gate is one function.** `views._confirms_here(signup, now)` holds the four
  conditions of 4427 and serves both the page and the POST; a POST that fails it falls through to the
  usual redirect back (302), or, on a session no longer open, to the page itself, as an unknown action
  does. `would_wait` costs its SUM only for a pending sign-up while editable (tested: a confirmed page
  runs no SUM).
- **4460g — The calendar condition** is today's plus `not would_wait`; `would_wait` is computed only for
  a pending, editable sign-up, so this is 4429's rule exactly.
- **4460h — The subject's title is `messages.subject_title(session)`.** One EXISTS (`title=`, not called
  off, `ends_at > now`, not itself), `chip_date` of the local start inside the installation's language;
  `build_message` sets `subject_title` for `CONFIRM` only, inside the override. A twin under way still
  counts (it has not ended). Titles compare exactly (case and punctuation count). The editor's preview,
  which calls `render_html_email` without it, falls back to the title (tested).
- **4460i — The HTML body's order.** The 4403 sentence keeps its `margin:0 0 16px` paragraph and moves
  above the lead-in; the button label is chosen with `{% if full_now %}…{% else %}…{% endif %}` around
  the two `translate … as label`. Without `full_now` the three templates render byte for byte as before
  (tested against them, kept as strings with their blob ids).
- **4460j — «My sign-ups».** The pending entry's state "Waiting list · not confirmed yet" carries its
  `# Translators:` comment in messages.py; the manage page's chip uses the same message. The docstring
  of `_entry` names the SUM.
- **4460k — The confirm page and the 404.** The template comments sit at the start of the new lines, so
  neither page gains a blank line: the 404 changes by exactly one paragraph.
- **4460l — Old templates kept as strings, and the one not kept.** signup_sent.html, manage.html and the
  three confirmation email templates are kept in tests/test_waiting_list_says_so.py with the blob ids
  of bea9c12 (rounds 86–88 change none of them, Ruling 4441). session_detail.html is not: round 87
  changes it, so a string of today's would stop matching the page once 86–88 land. The full card is
  tested by its markup instead, and the open pages by the existing pins (`PAGES_BEFORE`,
  `PAGES_BEFORE_ROUND_63`, `PAGES_NONE`), which hold unchanged.
- **4460m — Tests that guard what must not change pass before the change too** (the forged and ignored
  flags, a party that fits, the email of a party that fits): each was given a positive control in the
  same test where that was possible (the same flag on a full session shows the chip), so the test as a
  whole failed before the fix.
- **4460n — Not done here.** No `.po` or `.mo` (the main session's, per the brief; 4434's recompiling
  of the .mo is left to it); `tests/test_german_round89.py` is xfail, and its test of the card, the
  confirm page and the 404 already passes on reused messages.

**Tests that moved:** test_waiting_list.py::test_confirmation_email_mentions_the_waiting_list_only_when_the_party_does_not_fit
(sentence before the link); test_waiting_member_pages.py::test_full_session_form_posts_a_signup (`?wait=2`)
and ::test_full_session_page_offers_the_waiting_list (the sentence inside `#signup`);
test_within_reach.py: the wrapper test rewritten and renamed
`test_the_wrapper_holds_the_capacity_and_ends_above_the_card_that_explains_the_full_session`;
test_button_style.py::test_the_main_buttons_are_the_ones_the_sheet_names (the home button joins the confirm
page's list, its manage links are secondary in both outcomes, the manage page's confirm button joins);
test_moment_of_joy.py (`before_round_89` for the waiting outcome in two tests). No pin, cap or hash moved.

**Seen in Chromium** (390 and 1280 px, light and dark): the sent page with and without the flag, the manage
page pending and waiting, pending and fitting, and confirmed, the confirm page of a waiting-list party,
the full session page in two columns, and the 404 (rendered with DEBUG off): axe finds no violations on
any of the 32.

## 5. Code review (Rulings 4461a–4461f)

The review of round 89 (05f9fbb..54b6d8c) found no High defect: GET, HEAD and prefetch never
confirm, a POST without the token is refused, the gate holds for confirmed, cancelled, waiting,
started, paid and other-identity cases, a double click confirms once, a session that filled up
meanwhile puts the party on the waiting list, the `?wait=` flag accepts only ASCII digits and
changes nothing stored, and no page tells whether an address is signed up. axe found nothing on
60 renders. The main session rules:

- **4461a — no promise for a party bigger than the session (Medium).** A pending party larger
  than the session's maximum can never be confirmed (the confirm view answers «full»). Such a
  sign-up gets no confirm button and keeps today's sentence; the gate asks the same public
  helper the confirm view uses (no private `_too_big` from a view). Test: a maximum of 3, a
  pending party of 2+2: no button, no «Your sign-up counts once you have confirmed it.».
- **4461b — no empty paragraph.** The confirm form takes site.css's `.way-on` class (its
  1rem space above), and the empty `<p>` around the CSRF token goes. The 16 px gap and the
  card-wide button stay (measured at 320, 390 and 1280 px).
- **4461c — the sent page's date in full for screen readers.** The short date line gets the
  date chip's hidden full date (`<span class="vh">, weekday, full date</span>`, Ruling 1903).
- **4461d — the tour says where the friendly 404 shows.** docs/test-tour.md's 404 step notes
  that with `DEBUG=1` Django shows its own page; the friendly page with «My sign-ups» shows
  without DEBUG (Docker).
- **4461e — example sessions are not twins.** The subject's date is added only when another
  coming session that is not an example has the same title, as every other «coming» query
  leaves examples out. Test: an example twin alone adds no date.
- **4461f — tests that prove what they say.** The query-count test measures the pending page's
  one query with `django_assert_max_num_queries`; the same-redirect test also covers a pending
  and a cancelled address; the .po entry «Waiting list · not confirmed yet» keeps one
  translator comment.

### What the fixes decided (Rulings 4461g…)

One commit per ruling, 7bd80d5..21314ed, each test failing before its fix where there was a fix:

- **4461g — The public helper is `services.too_big(session, size)`** (4461a), the former `_too_big`
  renamed, so `confirm_signup`, `rejoin_signup`, `change_numbers`, `party_would_wait` and the
  manage page's gate ask the one function. `views._confirms_here` gains `not too_big(...)`: the
  page and the POST both follow it, and a too-big party's `confirm` POST falls through to the
  usual 302 back to its page, as any failed gate. Such a page is the pending page of before round
  89: the amber chip, «Not confirmed yet. Please open …», and **Add to calendar** (it never
  waits, so 4429 keeps the button). Tested at the edge: a party of exactly the maximum (2+1 on 3)
  still gets the button. The confirmation and «My sign-ups» emails of such a party are not
  changed (not in the ruling; their link answers «full» as before).
- **4461h — The form's markup** (4461b): `<form class="way-on" method="post" action="/m/<token>/">`,
  the token's hidden input and the button directly in it; the class first, as the project's other
  forms write it. No CSS changed. Measured in Chromium at 320, 390 and 1280 px, German and English,
  light and dark: 16 px from the sentence to the button, the button exactly the card's inner width
  (244, 314, 500 px), no paragraph in the form; axe finds nothing on the 60 renders (sent page with
  and without the flag, the manage page waiting, fitting and too big).
- **4461i — The hidden full date** (4461c) is the date chip's own markup, `<span class="vh">,
  {{ …|date:"l" }}, {{ …|date:"DATE_FORMAT" }}</span>`, right after the short date and before
  `·&nbsp;`; no new message. A screen reader hears «Do 24.12., Donnerstag, 24. Dezember 2026 ·
  14:00–17:00»; in English Django's date format gives «Thursday, Dec. 24, 2026», as on a chip. The
  test renders `_date_chip.html` for the same session and finds its hidden span in the line. The
  visible line and its height (26 px) do not change.
- **4461j — The tour** (4461d) says «with Docker» the friendly page shows, and «without Docker, with
  `DEBUG=1`» Django's own «Page not found (404)» (its heading, checked). No test: no test reads the
  tour.
- **4461k — Example twins** (4461e): `is_example=False` joins the one EXISTS query; the session
  itself may be an example (its real twin still dates the subject). The README's «another coming
  session» stays: «coming» already leaves examples out.
- **4461l — The two tests of 4461f that had no fault to find** passed before their change, as the
  code was right. Each was shown to catch, by a temporary change to views.py, what the old test let
  through: the pending page paying its SUM twice (the old test measured only a confirmed page), and
  no `?wait=` for an address already pending or cancelled (the old test knew only a confirmed one).
  The query test measures against a confirmed page of the same session after a first visit of each
  (`django_assert_max_num_queries(len(plain) + 1)`, exactly one query more, the one SUM), so it
  does not pin the page's other queries; it is renamed
  `test_would_wait_costs_one_query_and_only_on_a_pending_page`.
- **4461m — The one translator comment** is messages.py's, which already names both places («in the
  «My sign-ups» email and on the page to change a sign-up»); the manage page's comment becomes a
  plain template comment pointing to it. The test reads the sources as makemessages does
  (templatize for templates, the comment ending on the line before the message) and checks a
  template's comment is seen. xgettext, run on the two files in the scratch folder, gives the
  entry one `#.` block. locale/ is not touched: the entry loses its second comment when the main
  session regenerates the catalogue.

**Tests that moved:** test_waiting_list_says_so.py: `CONFIRM_BUTTON` (the form's new markup),
`date_line` (with `full_date`), test_the_date_line_has_the_year_when_it_is_another_years,
test_the_redirect_is_the_same_…, the query test (renamed); test_german_round89.py::
test_the_sent_page_says_waiting_list_in_german (the German full date in the line). No pin, cap or
hash moved; site.css and signup-bar.css untouched.
