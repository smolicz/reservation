# Round 51: a look for a season

The families' side, set by the organiser. A club can already save up to six looks of its
own (round 34) and go back to a recent one (round 16). But a seasonal look — a winter
blue in December, the spring fair's colours for two weeks — means changing the look
twice: once on the first day, and again, by hand, when the season is over. A club that
forgets keeps the Christmas look until March.

This round lets the organiser **plan** one of their saved styles for a stretch of days.
On those days the families' pages wear it. The day after, they go back to the club's
own look, with nothing to undo.

## 1. Why

- **Shop builders sell it as an add-on.** Shopify has several paid apps that publish a
  theme for a date range and switch back afterwards. WordPress has a plugin that sets a
  theme between a start and an end date. The pattern they share:
  - a saved look;
  - a first and a last day;
  - an automatic return.
- **For a volunteer-run club the return is what matters.** The look is set by whoever
  has time that week. A switch back that needs nobody is the difference between a
  seasonal look and a stale one.
- **It builds only on what exists:**
  - the saved styles (round 34);
  - the look fields (`LOOK`);
  - `theme_from()`;
  - the editor's sections (round 36).

  Nothing about the families' pages has to learn anything new: they already draw any
  look.

## 2. Rulings

- **Ruling 808 — the model.**
  - `theming.PlannedLook(StoredLook)` adds:
    - `name` (up to 40 characters, the style's name at planning time);
    - `starts_on` and `ends_on` (dates, inclusive);
    - `planned_at` (auto).
  - Planning **copies** the style's look into the row, as earlier looks do. Changing
    or removing the saved style later does not change a plan; the plan stands alone,
    like every `StoredLook`.
  - Migration `theming` 0021.
- **Ruling 809 — which days.**
  - A plan applies when `starts_on <= today <= ends_on`, where today is
    `timezone.localdate()` (the club's time zone). It starts at local midnight and ends
    at the next midnight after `ends_on`.
  - Plans may not overlap: the form refuses a plan that shares a day with another, and
    names it.
  - A plan's last day may not be before its first, nor in the past.
  - At most six plans are kept, the number the saved styles have.
- **Ruling 810 — what the plan changes.**
  - Only the `LOOK` fields:
    - accent and second colour;
    - background and pattern;
    - fonts;
    - corners;
    - card style;
    - motion;
    - header;
    - layout;
    - text size;
    - dark mode.
  - The club's name, logo, cover, welcome text, notice, contact and every other
    setting stay the club's own.
  - `current_theme()` becomes `theme_from(planned(Appearance.load()))`. `planned()`
    returns the appearance unchanged when no plan applies. Otherwise it returns a
    **copy** with the plan's `LOOK` values. The cached object is never mutated.
  - Everything that reads `current_theme()` follows:
    - the pages;
    - the emails sent that day;
    - the poster;
    - the share picture;
    - the manifest and the icons.
- **Ruling 811 — the cache.**
  - The active plan is looked up once per request, through the cache:
    - key `planned-look:<local date>`;
    - 60 seconds, as `Appearance.load()`;
    - cleared when a plan is saved or removed.

    So the switch happens within a minute of local midnight, and at once after an
    edit.
  - No scheduled job is needed: the date decides.
- **Ruling 812 — versions.**
  - `Theme.version`, which busts the icons', the share picture's and the cover's URLs,
    becomes `version_of(updated_at)` combined with the active plan's id and `planned_at`
    (or 0 for none). So an icon drawn in the plan's colour is not served from a cache
    after the plan ends.
  - The logo and cover bytes do not change with a plan. Their URLs may change with it;
    this is accepted, because it is a few new requests twice a season.
- **Ruling 813 — the editor.** A new part of the «Eigene Stile» section, shown when the
  club has at least one saved style and the user may change the look:
  - «Für eine Zeit planen»: a choice of the saved styles, «vom» and «bis» as date
    inputs, and the help text «Die Website zeigt diesen Stil an diesen Tagen und kehrt
    danach von selbst zum Aussehen oben zurück.» These are three optional fields of the
    Appearance form, `plan_style`, `plan_from` and `plan_until`, saved with it, as
    «Diesen Look als Stil speichern» is.
  - Then the list of plans to come, each as «Advent, 1.–26. Dezember 2026», with a
    «Entfernen» tick (`remove_plans`), as the saved styles have.
  - A plan running today is marked «läuft jetzt».
  - **Validation:**
    - all three of `plan_style`, `plan_from` and `plan_until`, or none;
    - Ruling 809's checks.

    The errors sit on the fields, in the editor's own error style.
  - Past plans are deleted when the form is saved. They are not shown.
- **Ruling 814 — the editor tells the truth.**
  - While a plan runs, a notice sits at the top of the editor: «Bis %(date)s zeigt die
    Website den geplanten Stil «%(name)s». Was Sie hier ändern, gilt ab dem
    %(next)s.»
    - `date` is the last day;
    - `next` is the day after it.
  - The editor's previews keep showing the club's own look, because that is what the
    form edits. The notice explains the difference between the previews and the
    families' pages.
  - Without a running plan, no notice.
- **Ruling 815 — earlier looks are not touched.** A plan beginning or ending is not an
  edit, so it records no earlier look. Saving the form records one as today, from the
  club's own look.
- **Ruling 816 — the families never see the mechanics.** No banner or label on the
  public pages says a look is planned. The page simply wears it.
- **Ruling 817 — tests (minimum).**
  - **The model:** the copy is independent of the style; the migration.
  - **`planned()`:** before, on, between and after the days, across the Zurich midnight
    (a frozen clock at 23:59:30 and 00:00:30 local); the cached appearance is never
    changed.
  - **The cache:** a new day's key; cleared on save and remove.
  - **The version:** it differs with and without a plan, and between two plans.
  - **The form:**
    - all-or-none;
    - overlap refused with the other plan's name;
    - past refused;
    - end before start refused;
    - a seventh refused;
    - remove;
    - past plans pruned on save;
    - a user without the change permission sees no planning fields.
  - **The editor's notice:** shown during a plan, in English and German, and not
    otherwise.
  - **The pages:**
    - the home page during a plan shows the plan's accent in its inline CSS, and the
      club's own the day after;
    - the club's name and notice are unchanged during a plan;
    - an email sent during a plan uses its accent.
  - **No earlier look** is recorded by a plan starting or ending.
- **Ruling 818 — the browser check.**
  - Plan a dark, card-layout style for today and tomorrow; the home and a session page
    wear it on a phone and a laptop.
  - The editor shows the notice and the club's own previews.
  - Move the clock (a plan for yesterday only) and the club's look is back.
  - Axe on the planning part of the editor.
- **Ruling 819 — not in this round.**
  - Plans that repeat every year.
  - Planning a ready-made style without saving it first.
  - A plan that changes the cover picture or the notice.
  - Telling families about a new look.

## 3. Words

| English | German |
|---|---|
| Plan for a while | «Für eine Zeit planen» |
| Style | «Stil» (existing) |
| from / until | «vom» / «bis» |
| The site shows this style on these days and then goes back to the look above by itself. | «Die Website zeigt diesen Stil an diesen Tagen und kehrt danach von selbst zum Aussehen oben zurück.» |
| %(name)s, %(days)s | «%(name)s, %(days)s» |
| running now | «läuft jetzt» |
| Remove | «Entfernen» (existing) |
| Until %(date)s the site shows the planned style “%(name)s”. What you change here applies from %(next)s. | «Bis %(date)s zeigt die Website den geplanten Stil «%(name)s». Was Sie hier ändern, gilt ab dem %(next)s.» |
| Choose a style, a first and a last day. | «Bitte Stil, ersten und letzten Tag wählen.» |
| This overlaps “%(name)s”. | «Das überschneidet sich mit «%(name)s».» |
| The last day is in the past. | «Der letzte Tag ist schon vorbei.» |
| The last day is before the first. | «Der letzte Tag liegt vor dem ersten.» |
| Up to six plans. Remove one first. | «Höchstens sechs Pläne. Bitte zuerst einen entfernen.» |

The main session adds the German after landing and proves it red first.

## 4. The builder check (Rulings 831–841)

A read-only check against the code. Where these rulings differ from §2 and §3, they win.

- **Ruling 831 — one cached list, not a key per day.** Replaces Ruling 811.
  - A day-keyed key would cost a query at every midnight. That breaks the pinned
    zero-query midnight test (`test_club_notice.py`). With no sentinel, it would also
    query on every call when there is no plan, which is most clubs, and the home page
    calls `current_theme()` once per session row.
  - So the plans of today and later are cached as **one list** under `theming.plans`,
    for 60 s, `[]` when there are none.
  - `planned()` picks today's plan from the list in Python, with
    `timezone.localdate()`. The switch is exact at local midnight and costs no query
    once the list is cached.
  - The cache is cleared by `post_save` and `post_delete` on `PlannedLook`, through
    `transaction.on_commit`, so a stale read inside the admin's transaction cannot
    refill it.
  - With one process (the image runs one worker), an edit shows at once. With several,
    the same 60 s applies as for `Appearance.load()`.
- **Ruling 832 — versions: only what the plan redraws.** Replaces Ruling 812.
  - The logo and cover URLs keep `version_of(updated_at)`. Their bytes never change with
    a plan, and their views compare `?v=` with exactly that value for their
    immutable caching.
  - `Theme.version` equals `version_of(updated_at)` byte for byte when no plan applies,
    so every existing URL and pinned test is unchanged.
  - With a plan, `Theme.version` is
    `int(sha256(f"{base}:{plan.id}:{version_of(plan.planned_at)}").hexdigest()[:13], 16)`.
    The icons, the favicon and the share picture use `Theme.version`, so they change
    with a plan.
  - The stamp reaches `theme_from` on the `planned()` copy as
    `appearance.plan_stamp = (id, planned_at)`, read with `getattr(..., None)`.
- **Ruling 833 — the families' things wear the plan; the organiser's area does not.**
  Refines Ruling 810.
  - **With the plan** (`current_theme()`, which is planned):
    - the families' pages;
    - the emails;
    - the share picture;
    - the manifest, icons and favicon;
    - the poster;
    - the printed programme and the door notices, which all hang where families read
      them.
  - **With the club's own look:** a new `own_theme()` (`theme_from(Appearance.load())`)
    for:
    - the admin chrome: `theming/context.py` uses it for requests under the admin's
      prefix;
    - the year page's chart colours;
    - the editor and its previews, which already read the club's own row.
  - **The one thing that cannot be split:** the editor's icon thumbnails draw from the
    same icon URLs as the home screen, so during a plan they show the plan. The editor's
    notice (Ruling 837) says so.
- **Ruling 834 — the form.**
  - The four fields (`plan_style`, `plan_from`, `plan_until`, `remove_plans`) are
    declared like `save_style_as`. The editor-sections pins of unshown fields and the
    field order gain them (literals only).
  - `plan_style`'s choices come from the styles the editor already reads, passed in.
    This keeps the pinned two reads of the styles' names per page.
  - `plan_from` and `plan_until` use `AdminDateWidget`, as `notice_until` does in this
    editor.
  - **What shows when:**
    - the planning fields show with at least one saved style;
    - `remove_plans` shows whenever plans exist, even with no style left, so a plan can
      always be removed.
  - `form.save_plans()` runs after `save_styles()`.
    - If the chosen style is ticked for removal in the same post, the form refuses with
      «Diese Vorlage wird gerade entfernt.».
    - If «Als Vorlage speichern» replaces it in the same post, the plan copies it as it
      stands after that.
  - **The overlap and the count:**
    - The overlap check ignores plans ticked for removal.
    - The count of six ignores those and past ones.
    - The check is repeated under the same lock the styles use, so two editors cannot
      both take the sixth place.
  - **Messages:** «Plan «%(name)s» gespeichert.» and «Pläne entfernt: %(names)s.»
  - **A plan-only save** still saves the appearance, so `updated_at` moves (as with
    any save), and it records no earlier look. Both are tested.
- **Ruling 835 — the days, completed.** Refines Ruling 809.
  - A plan may start in the past if it has not ended (yesterday to tomorrow is fine).
  - A database `CheckConstraint(ends_on__gte=starts_on)`.
  - Ordering `starts_on, id`, so the lookup is decided even if code writes overlapping
    plans.
  - An index on `ends_on`.
- **Ruling 836 — how a plan's days read.**
  - One day: `DATE_FORMAT` («24. Dezember 2026»).
  - Otherwise: the first and the last day, each in `DATE_FORMAT`, joined by « – »
    («1. Dezember 2026 – 26. Dezember 2026»). It is the same in every language, with
    no shortened forms to get wrong.
  - «läuft jetzt» sits inside the remove box's label, after the days.
- **Ruling 837 — the notice tells the truth.** Replaces Ruling 814's sentence.
  - «Bis %(date)s zeigt die Website, mit ihren Symbolen und Bildern, die Vorlage
    «%(name)s». Änderungen am Aussehen gelten ab dem %(next)s, alles andere sofort.»
  - `next` is the first day after the plan that no later, adjacent plan covers.
  - It sits as a `<p>` inside the editor's fields block, before the presets, and adds no
    fieldset.
- **Ruling 838 — the club's own words.** The editor says «Vorlage» and «Erscheinungsbild»,
  not «Stil» and «Look» (section «Eigene Vorlagen»). §3 becomes:

  | English | German |
  |---|---|
  | Plan for a while | «Für eine Zeit planen» |
  | Template (the field) | the existing "style" wording of the section: «Vorlage» |
  | from / until | «vom» / «bis» |
  | The site shows this template on these days and then goes back to the look above by itself. | «Die Website zeigt diese Vorlage an diesen Tagen und kehrt danach von selbst zum Erscheinungsbild oben zurück.» |
  | running now | «läuft jetzt» |
  | Remove plans | «Pläne entfernen» |
  | the notice | as Ruling 837 |
  | This template is being removed. | «Diese Vorlage wird gerade entfernt.» |
  | Plan “%(name)s” saved. | «Plan «%(name)s» gespeichert.» |
  | Plans removed: %(names)s. | «Pläne entfernt: %(names)s.» |

  The four error messages of §3 stay. The English is written by the implementer in the
  editor's existing English (it says "style").
- **Ruling 839 — the model, completed.**
  - Migration `theming` 0021, matching `makemigrations --check`.
  - `Meta.ordering`.
  - Copying a style goes through `LOOK` (`getattr(style, name)`), with `heading_font`
    as stored.
- **Ruling 840 — tests, added:**
  - a plan-only post records no earlier look and leaves the first-steps card's "look
    done" as it was;
  - the midnight tests use `test_club_notice.py`'s `at_zurich` helper;
  - the zero-query midnight test stays green with a plan and without;
  - admin pages keep the club's own colours during a plan, and the families' pages do
    not;
  - the logo and cover URLs are the same with and without a plan.
- **Ruling 841 — the editor script is not touched.** `appearance-admin.js` reads named
  fields only, so new fields need nothing from it. Its pinned hash stays.

## 5. What was built (Rulings 842–853)

Where the build differs from or adds to §2–§4, these record what was done.

- **Ruling 842 — a plan refused at the last moment is said.** `save_plans()` checks the
  count and the days again, and that the style still exists. If one fails, nothing is
  planned and a warning says so: "The style “%(name)s” was not planned: the plans or
  styles changed meanwhile. Check them and plan it again." It is a new msgid.
- **Ruling 843 — the form reads the styles, the editor reuses them (refines Ruling
  834).** The admin builds the form itself, so it cannot pass a list in. The form reads
  the styles once, when the plan's choice or the editor first needs them
  (`form.styles`). `render_change_form` takes that list for the style buttons and the
  earlier looks. The page still reads the styles' names twice.
- **Ruling 844 — the labels.** The plan's choice is labelled "Plan for a while", with no
  separate "Style" label: the section can have no sub-heading, no new fieldset and no
  description. Its first option is Django's own "---------". "from" and "until" have the
  msgctxt `plan` and a translators' note, so they never meet another "from".
- **Ruling 845 — a plan's box label.** "%(name)s, %(days)s" (Ruling 836), and for a plan
  running today, " (running now)" after it, in brackets: «Advent, 1. Dezember 2026 –
  26. Dezember 2026 (läuft jetzt)». "Running" is decided by the dates.
- **Ruling 846 — the messages.** "Plans removed: %(names)s." comes once, with the ticked
  plans' names joined by ", ", before "Plan “%(name)s” saved.". Ended plans are removed
  without a message.
- **Ruling 847 — the checks' order.** A last day before the first is said before one in
  the past. An overlap (on "from") and a seventh plan (on the style) can both show in one
  post. An unknown style or an unreadable day shows only its own field's error.
- **Ruling 848 — the notice is for those who edit.** A viewer of the editor sees no plan
  name and no plan field, as with the styles' names (Ruling 401), so there is no notice
  for them either. The notice reads the plans fresh from the database, as the editor
  reads the saved look, not the 60-second list.
- **Ruling 849 — the notice's look.** The admin's `p.help` is 11 px in the quiet colour.
  The notice is 13 px in the text colour, on the darker background, with a bar in the
  club's link colour (`.appearance-fields p.appearance-plan-notice`, in the editor's own
  style block). site.css is not touched.
- **Ruling 850 — the first steps and a plan-only post (Ruling 840).** Every save in the
  editor writes an admin log entry, and that alone marks the look step done.
  So a plan-only post adds nothing of its own. The tests check that it records no
  earlier look and that a running plan does not mark the step done.
- **Ruling 851 — one pinned test gains a line.**
  `test_the_form_follows_the_sections_and_meta_keeps_the_look_first` pins the form's
  order where every field is shown. "Remove plans" shows only while a plan is kept, so
  the test creates one. The other pins changed only their literals.
- **Ruling 852 — the home page's query ceiling.** With a cold cache the home page reads
  the plans' list once more, so `test_home_uses_a_fixed_number_of_queries` allows 7, not
  6. With a warm cache it reads nothing more. The midnight tests stay at zero queries.
- **Ruling 853 — the model's names.** "planned look" and "planned looks" are new msgids.
  The model is not in the admin, so no page shows them.

## 6. The browser check after landing (Ruling 891)

- **What was checked (Ruling 818):**
  - A dark card style, «Winterabend», was planned for today and tomorrow on the check
    server. The home and session pages wore it at 390 and 1280 px (`data-mode="dark"`,
    its accent, its fonts and bold cards). The admin kept the club's green.
  - The editor showed «Bis zum 17. Dezember 2026 zeigt die Website – auch mit ihren
    Symbolen und Bildern – die Vorlage «Winterabend». Änderungen am Erscheinungsbild
    gelten ab dem 18. Dezember 2026, alles andere sofort.».
  - Axe found nothing on the editor.
  - Moved to yesterday only, the plan let the club's own look return, and the editor's
    notice went.
- **Ruling 891 — the remove boxes' labels take their width.**
  - Django's `.aligned label` gives every label in a form row 160 px, the checkbox
    labels inside `#id_remove_plans` too. So «Winterabend, 16. Dezember 2026 – 17.
    Dezember 2026 (läuft jetzt)» ran over five narrow lines.
  - The editor's style now has `.aligned [role=group] label{width:auto;min-width:0}`.
    Only the two tick-box lists (the `NamedBoxes` widget) carry `role=group` inside the
    form. The label is two lines at 390 px and one at 1280 px.
  - The first version named the two fields' ids in the rule. That put the word
    `remove_plans` into a viewer's page, and the test that a viewer sees no planning
    field caught it. The rule names no field now.
  - The test is `tests/test_plan_labels.py`.

## 7. The code review (Rulings 970–974)

A review of the theming diff of rounds 51 and 52 found these. Each fix has its test in
`tests/test_plan_edges.py`, which failed before the fix.

- **Ruling 970 — a plan's last day is at most two years ahead.**
  - A plan from today until 31.12.9999, meaning "for ever", was saved. From then on the
    editor answered 500 for every editor: `next_free_day` added a day to the last date
    there is. Nothing in the editor could remove the plan.
  - `_check_the_plan` now refuses a last day more than two years after today (the same
    date, the 29th of February as the 28th): «The last day can be at most two years
    ahead.» on the last-day field. A plan is for a while; the club's own look is the one
    for good.
  - `next_free_day` stops at `date.max`, so a plan saved before this ruling still lets the
    editor open.
- **Ruling 971 — a pasted code is taken over once.**
  - The paste box kept its code after the script had filled the fields. Saving then took
    the code over again on the server (Ruling 876) and undid every change made after the
    paste, such as a colour or a ready-made style.
  - `look-code.js` now empties the box once it has filled the fields. Only a page without
    the script posts the code, and there the code is the only way the look changes.
- **Ruling 972 — no refusal that the page can't show.**
  - The style and plan fields (`OPTIONAL_FIELDS`) were always in the form, even when the
    editor didn't show them. A plan ticked for removal that ended at midnight while the
    page was open, or a style removed on another page, refused the whole post with
    «Please correct the error below.» and no error to correct.
  - Two changes:
    - The admin's `get_form` leaves out the fields its page doesn't show.
    - The remove boxes leave out ticked rows that are gone instead of refusing them
      (`GoneIsFine`). A gone row is gone either way, and ended plans are pruned on save
      anyway.
  - A plan of a style that is gone, with no style left, is dropped with the hidden field.
    The page after saving shows no plan.
  - The logo's and the cover's remove ticks stay in the form: a tick box can't refuse.
- **Ruling 973 — a code longer than 400 characters: no change.** The script has no length
  limit, but the paste box has `maxlength="400"`, so a browser never holds a longer code.
  The five control characters that Python reads as spaces and the script doesn't
  (U+001C–U+001F, U+0085) are left as they are; no messenger puts them around a code.
- **Ruling 974 — pasting when the saved look has no code: no change.** When the stored
  look is one this version can't write (Ruling 872), the row shows a dash and the script
  doesn't start, so a paste takes effect only on Save. This happens only after a downgrade.
