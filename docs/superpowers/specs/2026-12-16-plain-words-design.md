# Round 50: plain words

Both sides, in German. The app writes Swiss German throughout: «ss», never «ß»,
«Anlass», the formal «Sie». Django's own German catalogue writes German-German, and its
words leak into the organiser area and, in one place, into a family's form.

- **The save buttons say two things.** Ours is «Speichern», which the project catalogue
  overrides. Django's other two are «Sichern und neu hinzufügen» and «Sichern und weiter
  bearbeiten».
- **«Geschichte»** (history) is the top tool on every change page. Its page is titled
  «Änderungsgeschichte: …». An organiser reads it as "story".
- **«Anlass zur Änderung auswählen»** is the title of the sessions list. Every list's
  title is «… zur Änderung auswählen».
- **«Neueste Aktionen»** and **«Meine Aktionen»** head the index's side box. They are
  Django's words, not the club's.
- **«Schließen»** is the close link of a pop-up.
- **The «Anmeldungen» clash.**
  - The app is called «Anmeldungen», and so is one of its three lists. The sidebar
    reads «ANMELDUNGEN: Anlässe, Anmeldungen, Kategorien».
  - The sign-up list's breadcrumb reads «Start › Anmeldungen › Anmeldungen».
- **A family's number fields.** A party size below 0 or above the limit, typed where
  the browser lets it through, gives Django's «Dieser Wert muss größer oder gleich 0
  sein.»: a technical sentence, with «ß».
- **Help text** under every admin field is 11 px (`0.6875rem`) grey.
- **The top tools** (Anwesenheitsliste, Kopieren, Verlauf, Absagen; Programm drucken
  and the rest on the list) are 26 px tall on a phone.

This round changes words, one app name, two sizes and two messages. It changes no data.

## 1. Why

The organiser critique, as minor findings:
- "Django's German leaks: «Geschichte», «zur Änderung auswählen», «Neueste Aktionen»,
  «Sichern» next to «Speichern», «ß» on a Swiss site."
- "The breadcrumbs repeat «Anmeldungen»."
- "Help text is 11 px grey, hard to read on a phone."
- "Touch targets are small."

Plain-language guides for public services ask for one word for one thing, everyday
words over system words, and the reader's own spelling. Swiss Standard German writes «ss»
where Germany writes «ß».

## 2. Rulings

- **Ruling 797 — Django's words, in the project catalogue.**
  - A module `signups/django_words.py` lists, with `gettext_noop` (and `pgettext_noop`
    where Django uses a context), every Django msgid this round re-words. So
    `makemessages` keeps them in `locale/de/LC_MESSAGES/django.po`, and the project
    catalogue, which `LOCALE_PATHS` puts first, wins over Django's.
  - The module is imported nowhere, and only the extraction reads it. A comment says
    so.
  - The English stays Django's.
  - For the JavaScript catalogue (`djangojs`), see Ruling 802.
- **Ruling 798 — one word for one thing.** The German:

  | Django's msgid | Django's German | Ours |
  |---|---|---|
  | Save and add another | Sichern und neu hinzufügen | «Speichern und neu hinzufügen» |
  | Save and continue editing | Sichern und weiter bearbeiten | «Speichern und weiter bearbeiten» |
  | Save as new | Als neu sichern | «Als neu speichern» |
  | History | Geschichte | «Verlauf» |
  | Change history: %s | Änderungsgeschichte: %s | «Verlauf: %s» |
  | Select %s to change | %s zur Änderung auswählen | «%s auswählen» |
  | Select %s to view | %s zum Ansehen auswählen | «%s auswählen» |
  | Recent actions | Neueste Aktionen | «Zuletzt bearbeitet» |
  | My actions | Meine Aktionen | «Von Ihnen» |

  These are the exact msgids in Django 5.2's catalogue, checked by a test that reads
  Django's `.po` for each.
- **Ruling 799 — no «ß», anywhere a person can see.**
  - Every msgid in Django's German catalogues for `django/conf`, `contrib/admin`
    (`django` and `djangojs`) and `contrib/auth` whose German has «ß» gets a Swiss
    translation in ours, with «ss», the wording otherwise kept. Examples:
    - «Schliessen»;
    - «Dieser Wert muss grösser oder gleich %(limit_value)s sein.»;
    - «Datum ausserhalb des zulässigen Bereichs».
  - The test reads those catalogues, collects every msgid whose German has «ß», and
    checks our German for each has none.
  - Language names («Weissrussisch» and so on) are included: the test is simpler
    without exceptions, and the list is short.
  - Our own catalogue already has no «ß». A test keeps it that way.
- **Ruling 800 — the app's name.**
  - `SignupsConfig.verbose_name` becomes the new msgid "Programme" («Programm»), so
    the sidebar reads «PROGRAMM: Anlässe, Anmeldungen, Kategorien». The breadcrumbs read
    «Start › Programm › Anmeldungen».
  - The msgid "Sign-ups" stays for its other uses, if any; the builder check lists
    them.
- **Ruling 801 — a family's numbers, in plain words.**
  - The public sign-up form's and the manage page's `adults` and `children` fields get
    `error_messages` for `min_value`, `max_value` and `invalid`. All three say «Bitte
    eine Zahl von 0 bis %(max)s eingeben.», with `max` the party limit, through one
    new msgid, "Please enter a number from 0 to %(max)s.".
  - Round 43's error summary and its links still work. Only the sentence changes.
- **Ruling 802 — the JavaScript words.**
  - Django's `djangojs` German has no «ß» in 5.2 (checked), and its «Jetzt», «Heute»
    and calendar words are fine.
  - Nothing is added for it. The test in Ruling 799 covers it, so a future Django that
    adds one fails here.
- **Ruling 803 — help text you can read.**
  - In `theming/templates/admin/base_site.html`'s style: `.help, div.help, p.help {
    font-size: .8125rem; line-height: 1.4 }` (13 px).
  - Its colour stays `var(--body-quiet-color)`, which the admin theme already keeps at
    ≥ 4.5:1.
  - The aligned forms' left margin for help (`form .aligned div.help` and
    `p.help`) is unchanged, so nothing shifts on a wide screen.
- **Ruling 804 — top tools you can tap.**
  - Below 768 px (`@media (max-width: 767px)`), `.object-tools a` gets
    `padding: 13px 15px; line-height: 18px` (44 px), and the list wraps with a 6px gap.
  - Above that, nothing changes.
  - The round 45 red «Absagen» keeps its colour.
- **Ruling 805 — tests (minimum).**
  - **Ruling 798:** each msgid is Django's own (read from Django's `.po`), and its
    German is ours. The German pages show none of «Sichern», «Geschichte», «zur
    Änderung auswählen» or «Neueste Aktionen» on:
    - the index;
    - the sessions list;
    - a session's change page and its history page;
    - the sign-ups list;
    - a sign-up's add page.
  - **Ruling 799:** the catalogue sweep, and that our own catalogue has no «ß».
  - **Ruling 800:** the sidebar's and the breadcrumbs' app name in German and English.
  - **Ruling 801:** −1 and limit + 1 posted for each field on both forms give the new
    sentence, in German and English. A valid post still works.
  - **Rulings 803 and 804:** the style strings.
  - Existing pins of the replaced German words change only their literals; the
    builder check lists them.
- **Ruling 806 — the browser check.**
  - Change page, list and index at 390 and 1440, German, light and dark.
  - The words are as ruled.
  - Help text is 13 px.
  - The top tools are at least 44 px tall at 390 and unchanged at 1440.
  - Axe shows no new violations.
- **Ruling 807 — not in this round.**
  - Renaming Django's «Benutzer» and «Gruppen» or the «Authentifizierung und
    Autorisierung» app.
  - The French and Italian Swiss languages.
  - The admin's date words (round 49 removes the shortcuts).

## 3. Words

| English | German |
|---|---|
| Programme (the app) | «Programm» |
| Please enter a number from 0 to %(max)s. | «Bitte eine Zahl von 0 bis %(max)s eingeben.» |

Plus the overrides in Rulings 798 and 799.

German is the point of this round, so the implementer writes it from these tables
(Ruling 823), and the main session reviews it.

## 4. The builder check (Rulings 820–830)

A read-only check against Django 5.2 and the code. Where these rulings differ from §2,
they win.

- **Ruling 820 — the numbers' message is built when it is shown.**
  - As first written, Ruling 801 crashes the page. Django's min and max validators pass
    only `limit_value`, so a message with `%(max)s` raises `KeyError` when it is
    rendered. The `invalid` error has no parameters, so it would show a literal
    «%(max)s».
  - So `signups/forms.py` builds one lazy string:
    `lazy(lambda: gettext("Please enter a number from 0 to %(max)s.") % {"max": MAX_PARTY}, str)()`.
    It is used for `min_value`, `max_value` and `invalid`. It is formatted in the
    language of the request that shows it.
  - Both fields live once, in `NumbersForm`, which the sign-up form and the manage page
    inherit, so one change covers both.
  - Round 43's summary lists both fields when both are wrong, so the sentence can
    appear twice there. That is accepted: each line links to its own field.
  - The manage page shows the sentence inline (it has no summary). It is tested there
    too, for −1, 21 and «x», in German and English.
- **Ruling 821 — help text: Django's own selector list.** Django's rule is `.help,
  p.help, form p.help, div.help, form div.help, div.help li { font-size: .6875rem }`
  (`base.css`). A shorter list loses on specificity. Ours repeats that exact list with
  `font-size: .8125rem; line-height: 1.4`. A browser check reads the computed size,
  13 px, on a field's help.
- **Ruling 822 — top tools: stronger selectors, the icons kept.**
  - Django pads `.object-tools a:link, .object-tools a:visited` at `3px 12px`.
    `.addlink` and `.viewsitelink` need 26 px on the right for their icon, so no
    `padding` shorthand is used.
  - Inside `@media (max-width: 767px)`:
    - `.object-tools a:link, .object-tools a:visited { padding-block: 13px;
      line-height: 18px }`;
    - `ul.object-tools { display: flex; flex-wrap: wrap; gap: 6px }`;
    - `ul.object-tools li, ul.object-tools li + li { float: none; margin: 0 }`.

    These beat `responsive.css`, which loads after the inline style.
  - From 768 to 1024 px Django's own rules stay. From 1025 px the sessions list keeps
    its own row of tools.
  - The red «Absagen» sets only its background, so it keeps its colour.
- **Ruling 823 — the module and the catalogue.**
  - Django has no `pgettext_noop`, and no ruled msgid has a context. So
    `signups/django_words.py` uses `gettext_noop` only.
  - `makemessages` never imports a module, so one imported nowhere is still extracted.
    `--no-obsolete` keeps it.
  - **In this round the implementer writes the German.** Every German string is in this
    spec, and the round is about the words. The implementer then runs `makemessages`
    and `compilemessages` and commits the `.po` and `.mo`. The main session reviews
    them.
- **Ruling 824 — two more of Django's words.**

  | Django's msgid | Django's German | Ours |
  |---|---|---|
  | Save and view | Sichern und ansehen | «Speichern und ansehen» |
  | This object doesn’t have a change history. It probably wasn’t added via this admin site. | Dieses Objekt hat keine Änderungsgeschichte. … | «Zu diesem Eintrag gibt es keinen Verlauf. Er wurde wohl nicht hier im Verwaltungsbereich erfasst.» |

  - «Schliessen» is the close button that view-only staff see on a change page, not a
    pop-up's. It is tested with a view-only user.
  - The tools' name in §2's list was already «Verlauf».
- **Ruling 825 — the «ß» sweep, exactly.**
  - In Django 5.2, the msgids with «ß» in the German of `conf`, `contrib/admin` and
    `contrib/auth` are these:
    - the minimum-value message (seen by organisers on Max. Personen and the cut-off);
    - the admin's wrong-password message («Groß-/Kleinschreibung», on the login page);
    - auth's username rule («großen», seen when staff add a user);
    - «Schließen»;
    - the float, big-integer, «Belarusian» and «Date out of range» messages and
      «Blockgröße», which nobody sees here.
  - **All of them** get Django's own German with «ß» → «ss», and nothing else changed.
    The implementer generates the `gettext_noop` lines from Django's compiled `.mo` files
    (read with `gettext.GNUTranslations`), so each msgid matches byte for byte, then
    reviews them.
  - The test reads the same `.mo` files (`conf`, admin `django` and `djangojs`, auth).
    For every msgid whose German has «ß», it checks that `translation.gettext(msgid)`
    under «de» has none. It reads the active translation, so a mistyped msgid fails.
  - A second test checks that our `.po` has no «ß». The source code's own
    `replace("ß", "ss")` for slugs is not a catalogue and is not scanned.
- **Ruling 826 — the app name reuses "Programme".**
  - The msgid "Programme" («Programm») already exists. It is the print page's heading.
  - The sidebar section «Programm» (sessions, sign-ups, categories) and the tool
    «Programm drucken» then name the same thing: the club's programme, edited in one
    place and printed in the other. That is intended.
  - "Sign-ups" becomes obsolete and leaves the catalogue. The models' own «Anmeldungen»
    is the separate lower-case "sign-ups".
  - The app name is shown in the sidebar, the index's app list and the Year page's
    breadcrumb. All three are tested.
- **Ruling 827 — the test traps.**
  - Pages checked for absent words carry no user text with «Geschichte» in it (no
    «Geschichten» in titles).
  - The «Sichern» check looks for that word, never inside «Speichern».
  - The new CSS is appended to `base_site.html`'s one-line minified style. The
    existing substrings that `test_admin_targets.py` and `test_appearance_admin.py` pin
    stay intact.
- **Ruling 828 — literals that move.**
  - `tests/test_year.py`: the breadcrumb's "Sign-ups" → "Programme".
  - `tests/test_failed_signup.py`: Django's "Ensure this value is greater than or equal
    to 0." → "Please enter a number from 0 to 20.".
  - `tests/test_programme.py`: a comment quoting «Anlass zur Änderung auswählen».
  - Nothing else pins the replaced words.
- **Ruling 829 — the browser check reads computed styles:**
  - 13 px help;
  - top tools at least 44 px at 390, unchanged at 1440;
  - the add link's icon not covering its text.
- **Ruling 830 — Ruling 805's German page checks add** the history page of a session
  made in code (the no-history sentence) and a view-only user's change page
  («Schliessen», «Speichern und ansehen» where shown).

## 5. Built (Rulings 830a–830h)

Where the build differs from or adds to §2 and §4, these record what was done.

- **Ruling 830a — the sweep finds eleven msgids.** Read from Django 5.2.20's compiled
  `.mo` files, §4's list holds, with two more:
  - «big-integer» is two msgids: "Big (8 byte) integer" and "Positive big integer";
  - auth has its own wrong-password message ("Please enter a correct %(username)s and
    password. …"), besides the admin's. The admin's login form replaces it, but other
    auth forms would show it.

  All eleven get Django's German with «ss» and nothing else changed. The admin's
  JavaScript catalogue has none, as Ruling 802 says.
- **Ruling 830b — Django's „…“ quotes stay.** The float message keeps Django's «Wert
  „%(value)s“ muss eine Fliesskommazahl sein.», because Ruling 825 changes only «ß».
  The app has no float field, so nobody sees it. The project's own German keeps «»
  quotes.
- **Ruling 830c — the module.** `signups/django_words.py` holds plain `gettext_noop`
  calls in two commented groups: the words of Rulings 798 and 824, then the sweep. The
  sweep's lines were generated from the `.mo` files and stay one msgid per line, even
  where long, so each matches byte for byte.
- **Ruling 830d — the JavaScript catalogue, tested directly.** `translation.gettext`
  reads only the `django` domain, so a `djangojs` msgid with «ß» would pass a lookup
  through it unnoticed. The test therefore checks that Django's `djangojs` German has
  no «ß» at all. A future Django that adds one fails there (Ruling 802).
- **Ruling 830e — where «Speichern und ansehen» shows.** Django shows it on an add page
  to a user who may add and view but not change. It is tested on the sign-up add page
  for such a user. A view-only user's change page shows only «Schliessen», and that is
  tested too. The list titles read «Anlass auswählen» and «Anmeldung auswählen»
  (Django fills in the singular).
- **Ruling 830f — the time-zone warning stays 11 px below 1025 px.** Django's
  `responsive.css` sets `.datetime .timezonewarning { font-size: .6875rem }` from
  1024 px down. That rule outranks the help list and loads after it. The warning
  («Achtung: Sie sind 1 Stunde hinter der Serverzeit.») appears only when the browser's
  time zone differs from the server's. The headless browser ran on UTC; an organiser in
  Switzerland does not see it. Ruling 821 repeats Django's list exactly, so it is left
  as Django has it.
- **Ruling 830g — tests and literals.**
  - All new tests are in `tests/test_plain_words.py` (53).
  - The «Sichern» check is `\b[Ss]ichern\b`, so it also catches «Als neu sichern». The
    «Geschichte» check ignores the first letter's case, so it catches
    «Änderungsgeschichte».
  - The German organiser pages, the view-only change page and the login error are also
    checked for «ß».
  - Re-pinned literals are exactly Ruling 828's three. `test_failed_signup.py` keeps
    its test name `…_keeps_djangos_own_messages_…`, though the children's line is now
    ours.
  - The README's paragraph on languages is re-wrapped around the new sentence.
- **Ruling 830h — the browser check (Chromium; index, sessions list, a demo session's
  change and history pages, sign-ups list; 390 and 1440 px; German; light and dark).**
  - **Words:** as ruled everywhere: «Zuletzt bearbeitet» and «Von Ihnen»;
    «Anlass auswählen»; the three «Speichern» buttons; «Verlauf» and «Verlauf: …»;
    «Start › Programm › Anlässe» and «PROGRAMM» in the app list. No «Sichern»,
    «Geschichte», «zur Änderung auswählen», «Neueste Aktionen» or «ß».
  - **Help text:** 13 px with an 18.2 px line, where it was 11 px. The one exception
    is Ruling 830f's warning at 390.
  - **Top tools at 390:** 44 px tall, where they were 26 px. They wrap with a 6 px gap
    and leave no sideways scroll. The red «Anlass absagen …» keeps its colour.
  - **Top tools at 1440:** the same size and position for every tool, with and without
    the new rules.
  - **The add link:** its text ends 6 px before the icon's left edge at both widths,
    and it keeps `padding-right: 26px`.
  - **A view-only user:** the change page shows «Schliessen», and its two tools are
    44 px tall at 390.
  - **Axe (WCAG 2.0–2.2 A/AA):** no new violations. Every violation found is identical
    with this round's CSS removed from the page:
    - `target-size` on the list filters' links (sessions 8; sign-ups 20 at 390, 14 at
      1440);
    - `scrollable-region-focusable` on the view-only change page's sign-ups table
      at 390.

    Both were there before this round.

## 6. After landing (Ruling 894)

- **Ruling 894 — Django's admin messages in the club's quotes.**
  - The app quotes with «…» everywhere, but Django's German admin catalogue uses „…“.
    So saving a session said «Anlass „Waldtag“ wurde erfolgreich geändert.», and the
    «Verlauf» page showed „…“ too (830b noted the float message).
  - `signups/django_words.py` now keeps every `contrib.admin` msgid whose German in
    Django 5.2's compiled catalogue has „…“: 18 of them, for the success messages, the
    history lines, the delete confirmations and «does not exist». Their German is
    Django's with «…».
  - Three mends while at it:
    - «„%(object)s“ hinzufügt.» becomes ««%(object)s» hinzugefügt.».
    - «… und kann nun unten um ein Weiteres ergänzt werden.» becomes «Unten können Sie
      gleich weitere erfassen.», which needs no grammatical gender.
    - «Breadcrumbs», the breadcrumbs' `aria-label`, was «„Brotkrümel“», read aloud
      with its quotes. It is now «Navigationspfad».
  - Left as Django's: `django.conf`'s „…“ messages. They follow only broken or forged
    posts (a float, a UUID, a primary key). The app has its own CSRF page and no
    clearable file input.
  - `tests/test_django_quotes.py` reads Django's own catalogue, so an upgrade that adds
    such a message fails it. It was red with the old catalogue (20 of 21). One existing
    pin changed in its literal (`tests/test_appearance_admin.py`).
