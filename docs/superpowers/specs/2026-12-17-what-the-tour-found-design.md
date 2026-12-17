# Round 74: what the tour found

A full run of `docs/test-tour.md` (at 9ec38ca, Chromium, phone 390 and laptop 1280/1440,
light and dark, German and English) found no crash and no HTTP 500. It found a handful of
places where the app says something wrong or shows something twice. This round fixes the
ones a family or an organiser would notice; the editor and the organiser lists get their
own rounds (75, 76).

## 1. Signing up again after deregistering (Ruling 2901)

Today: a family deregisters, later fills in the form again with the same address. The
email says «Sie stehen für diesen Anlass bereits auf der Liste» and links to a page that
says «Sie sind von diesem Anlass abgemeldet» with a bare «Sign up again» button. The numbers
just typed are lost, and the email contradicts the page.

- **2901a — the email says what happened.** `request_signup` already sends the manage link
  for a sign-up that is not pending (Rulings 1624, 1650e: nothing of it changes from the
  form, because the form proves nothing about the address). For a **cancelled** sign-up
  the email gets its own words, in the text and HTML parts:
  «You deregistered from this session. To sign up again, open this link:» (new msgid,
  with a translator note). Confirmed and waiting keep their words. The subject stays.
- **2901b — the numbers just typed travel in the link.** For a cancelled sign-up the link
  is the manage address with `?adults=N&children=M#rejoin`, N and M the numbers from the
  form. Numbers only: never the name or the answer (private text does not go into an
  address). The page reads them only to fill the form; nothing is written until the
  family presses the button.
- **2901c — the page asks for the numbers.** On the manage page of a cancelled sign-up
  that can still be changed, «Sign up again» becomes a section `id="rejoin"` with a
  heading «Sign up again», the two number steppers and, when the session has a question,
  the answer box (filled with the sign-up's last answer), then the button «Sign up again».
  The steppers start at the numbers from the address when both are valid for the form
  (else the sign-up's own). `steppers.js` loads for this page too.
- **2901d — rejoining takes the numbers.** `services.rejoin_signup(signup, now=None, *,
  adults=None, children=None, answer=None)` writes the numbers (and the answer when given)
  in the same transaction before it checks the fit; `None` keeps what is there, so an old
  tab's post without numbers still works. Too many people: «There are not enough places
  left for that many people.» at the form, the typed numbers kept in it, nothing written.
  The three outcomes stay as they are (place, waiting list, back to pending).
- **2901e — the sent page stays the same** for every address (Ruling 1203): it never tells
  whether the address was known.

## 2. The door notice of a called-off session (Ruling 2902)

The printed A4 notice of a called-off session shows the «Cancelled» stamp and «This
session has been cancelled.» but not the organiser's reason, and still prints the
description («Warme Kleider mitbringen!»), which no longer applies.

- The reason (`session.cancel_reason`, at most 300 characters) is printed under the
  sentence, in the same size as the sentence's text, not bold.
- The description is left out for a called-off session (the view passes none).

## 3. The organiser's own words on the print pages (Ruling 2903)

The poster and the printable programme are drawn in the installation's language, because
families read them (they stay so). Their toolbars («Back to the session», «Print without
picture», «Print») are for the organiser and are not printed: they follow the page's
language, as the rest of the organiser area does. The view keeps the request's language
before the override and the template wraps the toolbar in `{% language … %}`; the
toolbar gets `lang="…"` when it differs from the sheet.

## 4. The look step of the first steps (Ruling 2904, declined)

Saving the Appearance page with only the club name changed also ticks «Make it look like
your club». That is Ruling 192: the look is on the same page, and keeping it is a choice
too. It stays; the tour now says so at 2.1.

## 5. The logo once (Ruling 2905)

With «Logo only in the header» the header shows the logo large. The welcome card then
repeats it; with no welcome text the card holds nothing but the logo (over the cover).
With the logo alone in the header, the welcome card leaves the logo out, and without a
welcome text there is no welcome card (Ruling 438 extended).

## 5b. A welcome card with a logo on a phone (Ruling 2915)

At 390 the welcome card puts the logo in a column of its own (site.css: `.welcome` is a
flex row, the logo up to 40% wide) and squeezes a long welcome text into the rest, about
190px wide, one word a line in places (tour shot 29-notice-phone-home.png). The row may
wrap: the text takes at least 15rem, so on a phone the logo stands above the text and on
a laptop both stay side by side. The rule goes into welcome.css (site.css is pinned),
which the home page then loads whenever there is a welcome text, not only with a
headline; cap 800 → 900. The editor's previews show the same.

## 6. A separator never dangles (Ruling 2906; see 2930)

At 390 the spotlight's date line breaks after its «·» («Donnerstag, 7. Januar 2027 ·»
then the time), and the calendar line on the subscribe card ends «In your calendar app ·».
A «·» between two parts never ends a line: the builder check lists every such line; each
gets one technique (to be chosen there) that keeps the dot with the following part or
hides it at a line's start.

## 7. Dates in another year (Ruling 2909)

The chips under «All N dates» read «Sat 1 Jan» for a date a year ahead. A chip whose date
is not in the current year adds the year («Sat 1 Jan 2028»), as the month headings do.

## 8. A session past midnight (Ruling 2910)

A session from 23:00 to 01:00 reads «23:00–01:00» everywhere, as if it ended before it
began. When the end is on a later day than the start, the end names its day (scope and
wording to be set by the builder check: where the time range is drawn, and whether one
template filter can draw them all).

## 9. «My sign-ups» answers in the page's language (Ruling 2911)

Ruling 1215 stands: the family asked from that page. The README's `LANGUAGE_CODE` line
says so: emails are in that language, except «My sign-ups», which answers in the language
of the page it was asked on.

## 10. The privacy page names a real address (Ruling 2913)

Without `PRIVACY_CONTACT` the privacy page names the sender address (`noreply@…` in a
test setup). It now names, in this order: `PRIVACY_CONTACT` when set, else the club's
contact address (Appearance, round 32) when set, else the sender address.

## 11. The printed home page (Ruling 2914)

Printing the home page prints the category filter chips and every «Sign up» button. On
paper both leave out (scope and file to be set by the builder check; site.css is pinned
and is not touched).

## 12. Words (Rulings 2907, 2908, 2912; main session)

- «Daten» meaning dates of sessions becomes «Termine»: «Weitere Termine», «Alle %(count)s
  Termine», «Termine anzeigen», «Termine», «Diese Termine gibt es schon.», «Bitte die
  Termine noch einmal prüfen.»
- The note email: «%(club)s schreibt Ihnen zu «%(title)s»:» (no article problem with any
  club name).
- The tour: 1.2 (figures stay 0 while only examples exist), 2.1 (Ruling 2904), 2.19 (new
  tab), 3.6 (no fixed count), 3.9 (untick the demo spotlight first), 4.7 (the demo's
  German names), 5.3/5.4 (counts agree).

## 13. The builder check (Rulings 2921–2932)

A read-only pass over the code before the plan. No migration is needed.

- **2921 — rejoining carries numbers and the answer.**
  - `services.rejoin_signup(signup, now=None, *, adults=None, children=None, answer=None)`:
    inside the lock, after the CANCELLED check, the numbers (and the answer when given)
    are set on the instance; `_too_big` checks the new party; they are written with a
    `save(update_fields=[…])` in the same `atomic`, so NotEnoughPlaces rolls them back.
    Existing callers pass `now` positionally and keep working.
  - The view: `action == "rejoin"` with numbers in the post builds
    `ManageForm(request.POST, session=session)`; valid → `rejoin_signup(…)` with them;
    invalid → the page again with the bound form. A bare `rejoin` post (old tabs, every
    existing test) keeps the sign-up's numbers. `error_at_numbers` also holds for a
    rejoin.
  - The template: the cancelled branch becomes `<section id="rejoin">` with
    `<h2>Sign up again</h2>`, a `<form class="card" … action="…#rejoin" novalidate>` with
    the same `.numbers` / `.field.number` markup as `#numbers`, the answer box when the
    session has a question, the error notice inside the section, and the button. No new
    CSS. `steppers.js` loads whenever the page is `editable`; `answer_box` becomes
    `editable and bool(session.question)`; `answer_text` stays empty for a cancelled
    sign-up.
  - `change_numbers` is unchanged: an «update» from a cancelled sign-up still writes
    nothing (Ruling 1665 stands for «update»). Ruling 1667h («Sign up again» comes back
    with the numbers it had) is superseded: it comes back with the numbers on the form.
- **2922 — the email and its link.**
  - `build_message(kind, signup, *, note="", rejoin=None)`; `rejoin=(adults, children)`
    sets `context["rejoin_url"] = urls.manage + "?adults=A&children=C#rejoin"`.
    `request_signup` passes it only for a cancelled sign-up. `urls.manage` itself is
    unchanged (other includes use it).
  - `manage_link_body.txt` and `.html` gain `{% elif signup.status == "cancelled" %}`
    with the new msgid and a translator note; the HTML button reads «Sign up again»
    (existing msgid) and links to `rejoin_url`.
  - The page reads the address's numbers with `NumbersForm(request.GET)` and uses them
    as the steppers' start only when valid (0–20 each, at least one person); otherwise
    the sign-up's own. Only on a cancelled sign-up's page.
  - The answer typed in the form is not carried (no private text in an address): the box
    starts with the sign-up's earlier answer. Ruling 1666's «your earlier answer stays»
    is therefore what the family sees.
- **2923 — the door notice.** `description` is empty for a called-off session;
  `{% if session.cancel_reason %}<p class="reason">…</p>{% endif %}` after the sentence;
  the inline CSS becomes `.cancelled p:not(.stamp){margin:0;font-size:1.5rem;
  font-weight:700}` and `.cancelled .reason{font-weight:400;overflow-wrap:anywhere}`.
  Plain text, as `_cancel_reason.html` shows it.
- **2924 — the toolbar's language.** Poster and programme views keep
  `toolbar_lang = translation.get_language()` before the override; the template wraps the
  `<nav>` in `{% language toolbar_lang %}…{% endlanguage %}` and adds `lang="…"` only
  when it differs from the sheet (so `<nav class="toolbar" aria-label="…">` stays as it
  is when they agree; tests match on it).
- **2925 — the logo once.** Two properties on the Theme: `welcome_logo` (a logo and not
  alone in the header) and `show_welcome_card` (welcome text; or a logo not alone over a
  cover; or a beside cover, which lives in the card). home.html uses them. Ruling 438's
  «over a cover the card stays» is narrowed: not when the logo is alone in the header.
  The known edge «a beside cover with no logo and no text draws nothing» is fixed by the
  same property.
- **2926 — the year on a chip.** `chip_date` compares the local year with today's; when
  it differs it uses `pgettext("date chip, another year", "D j M Y")` (German «D j.n.Y»,
  «Sa 1.1.2028»). The screen-reader text already has the year.
- **2927 — past midnight.** One place: `signups/templatetags/daywords.py`. A private
  `_range(start, end, dash)`; `time_range` (word joiners) and a new `time_range_plain`
  (plain dash, for emails, WhatsApp texts, the poster, the attendance list, the head
  description, per Rulings 633/729). Same day: as today. The next day:
  `pgettext("time range, ends the next day", "%(start)s–%(weekday)s %(end)s")` with the
  short weekday («23:00–Sun 01:00», «23:00–So 01:00»). Two days or more later: the end
  names its date in the chip format («10:00–Sat 8 Aug 16:00», «10:00–Sa 8.8. 16:00»),
  its own msgid. Not «(next day)»: too long for the 186px facts column at 390. Every
  family-facing range uses it: cards, spotlight, session facts, emails (`_when.txt`),
  poster, programme (its own `ends_another_day` folds into the filter), share text,
  link card (drawn as pixels: check the fit at its widths), its alt text, share
  picture, attendance list, head description.
- **2928 — the privacy contact.** settings: `PRIVACY_CONTACT = os.environ.get(
  "PRIVACY_CONTACT", "")`; the view: `settings.PRIVACY_CONTACT or
  current_theme().contact_email or settings.DEFAULT_FROM_EMAIL`. README lines on
  `PRIVACY_CONTACT` follow.
- **2929 — printing the home page.** A new `signups/static/signups/home-print.css`
  (`.category-row,.spotlight .button{display:none}`), linked from home.html with
  `media="print"`, cap 150 bytes with a test.
- **2930 — separators: the dot goes with what follows.** A no-break space after the dot
  (`·&nbsp;` / `·\u00a0`) in the spotlight's date line (msgid and German msgstr), the
  subscribe card's links, the session facts (`</strong> ·&nbsp;…`) and the people line.
  The line can then break only before the dot. No CSS.
- **2931 — rejoining with more people under a paying module (accepted).** A sign-up that
  had a place and comes back larger gets the place without a new checkout, as
  `change_numbers` does today; the only payment module shipped is pay on arrival.
- **2932 — category labels (deferred).** Their dot is drawn by site.css
  (`.category-label:not(:last-child)::after`), which is pinned; a dot at a line's end
  there stays a known limit.

## 14. What the builder decided (Rulings 2950a–2950p)

- **2950a — rejoining takes the numbers.** Ruling 1667h («signing up again keeps the
  numbers») gives way to 2901d: the numbers come from the form. A post without them (an
  old tab) keeps the stored numbers, as 2901d says; `tests/test_sign_up_again.py` pins
  both.
- **2950b — the form to sign up again posts to its own section.** It posts to
  `…#rejoin`, and its errors stand in that section, not at «Change numbers».
  `tests/test_saved_titles_links.py`: the test of the old bare button became
  «signing up again posts to its own section»; its top-of-page error test now uses a
  closed session's refusal of a cancellation, the error that still goes to the top.
- **2950c — a deregistered sign-up shows its answer box.** With a question, the box under
  «Sign up again» holds the last answer (2901c). `tests/test_family_answer_pages.py`
  expected no box and no «answer given» line for a cancelled sign-up; it now expects the
  box with the earlier answer, still without that line.
- **2950d — one set of fields, two forms.** `signups/_manage_fields.html` (the error
  notice, the form's own errors, the steppers and the answer box) is included by
  «Change numbers» and by «Sign up again». The email to a family that deregistered also
  gets the HTML button «Sign up again» (existing msgid) to the same link. In
  `manage_link_body` the branches are now waiting / not cancelled / cancelled, so the
  translator note stands before the new msgid only, in the HTML template only (one note
  per msgid is enough).
- **2950e — welcome.css comes with any welcome text** (the phone rule of 2915 needs it
  for the plain style too). The home pages pinned by hash (`test_card_style`,
  `test_motion`, `test_dates_on_one_card`) are compared through `before_round_74`, which
  takes out exactly one welcome.css link, at most one print sheet link (2950o) and the
  spotlight's no-break space (2930), each found exactly where expected, so the hashes
  still say nothing else changed.
- **2950f — the welcome card's two edges.** `.welcome > p` gets `min-width: 0` with the
  text's `flex: 1 1 15rem`, so a long word never pushes the card wider than the phone.
  A beside cover with the logo alone in the header and no welcome text still shows the
  card (with only the cover), as `show_welcome_card` says.
- **2950g — the no-break space after the dot.** Templates that only make HTML write
  `&nbsp;`; `_people.html`, which text emails also use, has the character itself (an
  entity would show as «&nbsp;» in a text email), as has the spotlight's msgid.
- **2950h — the joined range.** On the families' pages a range that names its end's day
  uses no-break spaces as well as the word joiners, so «23:00–Sun 01:00» never breaks.
  An end two days or more later («10:00–Wed 13 Oct 16:00») may go to the next line after
  the dash, and only there: at 320 pixels the facts column otherwise broke it inside
  «16:00». The end's date never names a year.
- **2950i — chips in the year of their sessions.** Six existing chip tests (four in
  `test_dates_on_one_card`, two in `test_german_round63`) use sessions in 2030; with 2926
  their chips would name the year, so they now run with today in March 2030 (a fixture),
  and the year has its own tests.
- **2950j — the programme writes the range as every page does.** Its own other-day words
  («14:00 – Sun 10, 11:00», msgid «programme: the end of a session on another day»,
  now unused) give way to the filter: «14:00–Sun 11:00» the next day,
  «14:00–Sat 9 Jan 11:00» later. Ruling 230 is kept: the weekday alone can only be the
  day after the date beside it, and a later end names its date.
  `tests/test_programme.py` and `tests/test_german_round18_19.py` follow.
- **2950k — the share picture keeps a long stay's end.** Its date line («Donnerstag,
  30. September 2027 · 10:00–Mi 13.10. 16:00») can be wider than the picture; it then
  takes the short weekday («Do, …») before any ellipsis. Measured: every next-day line
  fits whole in all four fonts, in both languages; the link card's hours fit at its
  narrowest column (rendered and looked at).
- **2950l — the descriptions' msgids.** The session page's description and its share
  line become «{{ weekday }}, {{ day }} · {{ times }} · {{ place }}» (with a translator
  note); the link card's description «%(title)s – %(weekday)s, %(date)s, %(times)s[,
  %(place)s]» (notes kept, with an example of the times). The call-off page writes the
  day as the attendance list does; the organisers' lists that already used `time_range`
  (the repeat page) name the end's day too (`tests/test_repeat_session.py`).
- **2950m — the door poster's reason.** `tests/test_tell_families.py` pinned Ruling 706
  (no reason on the door notice); 2902 turns it, and the test now finds the reason there.
- **2950n — the reason's weight on paper.** `.cancelled p:not(.stamp)` counts as two
  classes and an element, so the reason's bare class lost and Chromium printed it bold.
  The rule is `.cancelled p.reason`, after the bold one, and pulls the reason to 4mm
  under the sentence (the notice's gap is 10mm).
- **2950o — when the print sheet comes.** home-print.css is linked only when the page
  has a category row or a spotlight, before welcome.css: tint.css stays the last sheet of
  the block (Rulings 1804, 2722).
- **2950p — the privacy setting.** `PRIVACY_CONTACT` is now empty unless set; the test of
  the setting says so, and the page's order (setting, club, sender) has its own test. The
  README's privacy paragraph and settings row and `.env.example` name the club's
  **Email for questions** as the fallback.

## Merged with round 75 (Ruling 2951a)

- **2951a.** Round 75's test of the editor's marks expected the welcome card's own logo with the
  logo alone in the header too; since Ruling 2905 the card leaves it out there, so the test
  expects the header's mark alone. The editor's script fills whichever places a preview has.

## The code review (Rulings 2952a–2952g)

A read-only code review of 788f2a2..2aacee8 found no high-severity bug; signing up again,
the time ranges, `chip_date`, the privacy order and the German held in every scenario it
tried. Its findings, ruled:

- **2952a — a test with a date in it fixes today (medium).** `test_the_chip_date_is_translatable`
  expects «Thu 24 Dec» for 24 Dec 2026 without fixing today; from 1 January 2027 the chip
  adds the year (2926) and the test fails on every run. It fixes today in 2026 the way the
  2030 tests fix theirs. Every test of `chip_date` or `time_range` that names a year is
  checked for the same flaw; the review ran the suite as if it were 4 Jan 2027, 1 Apr
  2027, 20 Dec 2027 and 5 Jan 2028 and found only this one.
- **2952b — the link card's renderer goes to 3 (low).** The card now draws an end on a
  later day («23:00–Sun 01:00»), but `card_version` did not change for those sessions, so
  the server's cache and the chat apps keep the old card. `CARD_RENDERER = 3`, with a note
  naming this ruling, as the constant's own comment asks.
- **2952c — a session that ends at midnight ends at 24:00 (low).** «22:00–Sun 00:00» reads
  as if the session ran into Sunday. An end at exactly 00:00 on a later day is the end of
  the day before, written «24:00»: «22:00–24:00» on one line, a Friday 10:00 to Sunday
  00:00 stay «10:00–Sat 24:00», three days or more «10:00–Sat 8 Aug 24:00». The calendar
  file keeps the real times. A session that starts and ends at the same midnight is left
  as it is. Tests in English and German pin each case.
- **2952d — the local-year test says what its comment says (nit).** It uses 00:30 on
  1 January in Zurich (still the year before in UTC) and renders the chip through a
  `Template`, which is where the local time is taken.
- **2952e — an old «Sign up again» tab on a sign-up that is no longer cancelled (nit).**
  The manage view builds the bound form for the rejoin only when the sign-up is
  cancelled; otherwise the post is a bare rejoin, which does nothing, and the page comes
  back without errors.
- **2952f — the last two dots keep with what follows (nit).** The phone sign-up bar
  («Sign up ·&nbsp;N places left») and the HTML emails' «Adults: … ·&nbsp;Children: …»
  line take the no-break space of 2930.
- **2952g — a privacy contact of spaces is no contact (nit).** `PRIVACY_CONTACT` is
  stripped, so a value of only spaces falls back to the club's address and then the
  sender.

Decided while fixing them:

- **2952h — the emails' party line keeps its msgid.** Its dot is inside the msgid
  «Adults: %(adults)s · Children: %(children)s», which the text emails share. `_facts.html`
  takes the translated line with `asvar` and passes it through `dot_keeps_with_next`
  (`signups/templatetags/separators.py`), which writes `·&nbsp;` after each « · »: German
  keeps its msgstr, and no new msgid is made. The text emails keep the plain space. A new
  msgid with its German msgstr, as the spotlight's line had (2930), would do the same.
- **2952i — the pinned pages and emails.** The session pages pinned by hash
  (`test_card_style`, `test_motion`, `test_dates_on_one_card`) go through
  `session_page_before_round_74`, and the 21 pinned emails (`test_heading_font`,
  `test_reach_the_club`) through `email_before_round_74`. Each turns exactly the one new
  no-break space back into a space (the sign-up bar's; the party line's in the confirmation,
  moved-up and reminder emails, and none in the others), so the hashes still say that nothing
  else changed (as 2950e).
- **2952j — what counts as midnight.** The end's local time is exactly 00:00: 00:01 stays
  «Sun 00:01», and midnight in UTC (01:00 in Zurich) is not midnight. A session from one
  midnight to the next reads «00:00–24:00». The organisers' lists that use `time_range` follow,
  as it is one filter.
