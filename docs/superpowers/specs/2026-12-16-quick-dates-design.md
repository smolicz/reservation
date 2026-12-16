# Round 49: quick dates

The organiser side. A session's start and end are each Django's split date and time widget:
- a text box «21.12.2026» with «Heute | 📅»;
- a text box «09:00:00» with «Jetzt | 🕐»;
- under each, on a device whose clock differs from the server's, «Achtung: Sie sind
  1 Stunde hinter der Serverzeit.»

On a phone:
- The calendar and clock pop-ups are Django's own, with 20 px targets.
- The time asks for seconds.
- The end date is typed again, although almost every club session ends on the day it
  starts.
- The warning names neither zone, so it tells an organiser who is travelling nothing
  useful.

This round uses the phone's own date and time pickers, drops seconds, and lets the end
follow the start's day. It adds one-tap durations. It changes no data and no saving.

## 1. Why

- **The organiser critique** (moderate): "Dates are awkward on phones: two small text
  boxes per moment, seconds, tiny Heute/Jetzt links and pop-ups. The end date must be
  retyped. Suggest native pickers and durations."
- **Native pickers.**
  - Modern browsers ship date and time pickers for `<input type="date">` and
    `<input type="time">`. They are keyboard and screen-reader accessible and much
    easier on a phone. A Django ticket opened this autumn asks the admin to use them.
  - Guides now recommend native date input by default, and separate day, month and
    year boxes only for memorable dates such as birthdays. A session's date is not
    one.
- **Keeping the duration.**
  - Calendars split on it. Apple Calendar keeps the duration and offers durations to
    tap. Thunderbird links start and end behind a toggle. Users of both complain when an
    end moves without being asked.
  - So this round moves only the end's **date**, only when it was the start's date (a
    same-day session stays same-day), and says so.
  - Durations are buttons the organiser chooses.

## 2. Rulings

- **Ruling 755 — the widget.**
  - `signups/admin.py` gets `NativeSplitDateTime(forms.SplitDateTimeWidget)`.
    - The date part is a `DateInput(attrs={"type": "date"}, format="%Y-%m-%d")`.
    - The time part is a `TimeInput(attrs={"type": "time", "step": "60"},
      format="%H:%M")`.
    - It keeps Django's `admin/widgets/split_datetime.html` template, so the «Datum:»
      and «Zeit:» labels stay with their `for`, through `date_label` and `time_label`.
  - `SessionAdminForm` uses it for `starts_at` and `ends_at` (Meta `widgets` or
    `formfield_overrides`, whichever the form already uses).
  - The inputs lose the `vDateField` and `vTimeField` classes, so Django's
    DateTimeShortcuts (Heute, Jetzt, the pop-ups and the server-time warning) no longer
    attach. Their scripts are no longer in the page's media, because no other field on
    the page uses them. The sign-up inline's dates are read-only.
  - Both inputs are at least 44 px tall at 390 px, and wide enough for the picker's
    text: date 11rem, time 7rem.
- **Ruling 756 — seconds and microseconds never make a change.**
  - A stored time with seconds (from code or an import) shows its seconds: the time
    input gets `format "%H:%M:%S"` and `step "1"` for that value only. Saving it
    unchanged keeps them.
  - The field's `has_changed` compares at the shown precision: the initial value with
    its microseconds dropped (Django's admin already drops them on save).
  - **Why it matters:** `save_related` emails every family when `starts_at` is in
    `changed_data`. A form that only re-saves the same minute must never email anyone.
  - This is pinned for:
    - a value with seconds;
    - one with microseconds;
    - one in whole minutes (posting the form back unchanged leaves `changed_data`
      empty);
    - and, from round 45, the change note's `data-saved-*` baselines, written in the
      inputs' own format so the script compares like with like.
- **Ruling 757 — input formats.**
  - Django always accepts ISO dates (`%Y-%m-%d`) and `%H:%M`, so no input formats
    change.
  - A browser without native pickers shows a text box that takes ISO text, with the
    help text «JJJJ-MM-TT» added to its placeholder through the widget's attrs
    (`placeholder="JJJJ-MM-TT"`, `pattern` not set). Typing «21.12.2026» there still
    works, because German input formats stay accepted.
- **Ruling 758 — the club's time zone, said once.**
  - Under the «Wann» heading (round 47's fieldset description), a line: «Zeiten in der
    Zeitzone des Vereins (%(zone)s).» The zone comes from `settings.TIME_ZONE`
    («Europe/Zurich»).
  - It replaces Django's per-field warning, which compared the device's clock with
    the server's.
- **Ruling 759 — the end follows the start's day.** A small script
  `signups/static/signups/admin-dates.js` (cap 1500 bytes, `defer`) does this:
  - On `change` of the start date, if the end date's value equals the start date's
    previous value, or is empty, it sets the end date to the new start date.
    - It then dispatches `input` and `change` on the end date, so round 45's change
      note sees the edit.
    - It writes «Das Ende ist jetzt am %(date)s.» into a polite live region under the
      end field, with the date as the date input shows it in the page's language
      (`toLocaleDateString` with `lang`, day/month/year numeric). The text comes from
      a `data-` attribute rendered by Django, with `{date}` replaced.
  - **It never changes the end's time**, and never changes an end date the organiser
    set to another day.
  - The previous start date is the value at `focusin`, kept per edit.
- **Ruling 760 — durations to tap.**
  - Under the end field: «Dauer:» and four buttons, «1 Std.», «1½ Std.», «2 Std.» and
    «3 Std.».
    - They sit in a `<div role="group" aria-labelledby>`.
    - They are rendered with the `hidden` attribute, which the script removes, so a
      page without the script shows no dead buttons.
    - They are `type="button"` and 44 px tall.
  - A tap sets the end to the start plus that duration, date and time, so a session
    from 23:00 lasting 2 hours ends the next day.
    - It dispatches `input` and `change` on both end inputs.
    - It writes «Ende: %(date)s, %(time)s» into the same live region.
  - With an incomplete start, the buttons do nothing and the live region says «Zuerst
    den Beginn eintragen.».
  - Their accessible names are the visible text. `aria-describedby` points at the
    «Dauer:» label for context.
- **Ruling 761 — the copy page.** A copy's proposed dates (round 19) render into the
  same widget, in the same formats. «Copy proposes next week» keeps its message.
- **Ruling 762 — what stays.**
  - The model, the form's validation (end after start, with its message), the change
    detection for the families' email, and the round 45 note.
  - The calendar feed, emails and the public pages: none of them render these widgets.
  - Django's date hierarchy and the list filters.
- **Ruling 763 — tests (minimum).**
  - The widget:
    - its input types, formats, step, labels and `for`;
    - no `vDateField` or `vTimeField`, and no DateTimeShortcuts or calendar script in
      the change and add pages' media.
  - Posting:
    - ISO values save;
    - German-format text saves;
    - an end before the start still errors with the existing message.
  - Ruling 756's four cases. «No email sent» is checked through `mail.outbox` for an
    unchanged re-save of each.
  - The time-zone line, in English and German, and that Django's warning is gone. The
    warning is JS-rendered, so the check is the absence of the script.
  - The script:
    - its cap;
    - `defer`;
    - linked only on the session add and change pages;
    - the group's markup, `hidden` until the script removes it;
    - the live region's markup;
    - the `data-` texts in English and German.
  - Behaviour runs in the browser check, as round 45's script's does.
- **Ruling 764 — the browser check.** Chromium at 390 and 1440, light and dark,
  German:
  - Native inputs open on click.
  - Changing the start date moves a same-day end and says so; it does not move an end
    on another day.
  - Each duration button sets the right end, including past midnight.
  - The round 45 note appears after a duration tap on a saved session with sign-ups.
  - An unchanged save sends no email.
  - Axe shows no new violations.
  - Firefox is not available in the container. This is recorded, not worked around.
- **Ruling 765 — not in this round.**
  - Repeating sessions («jeden Samstag»).
  - A duration field in the model.
  - Changing the deregistration cut-off's input.
  - The sign-up forms' dates (there are none).

## 3. Words

| English | German |
|---|---|
| Times are in the club's time zone (%(zone)s). | «Zeiten in der Zeitzone des Vereins (%(zone)s).» |
| Duration: | «Dauer:» |
| 1 h / 1½ h / 2 h / 3 h | «1 Std.» / «1½ Std.» / «2 Std.» / «3 Std.» |
| The end is now on {date}. | «Das Ende ist jetzt am {date}.» |
| End: {date}, {time} | «Ende: {date}, {time}» |
| Enter the start first. | «Zuerst den Beginn eintragen.» |
| YYYY-MM-DD | «JJJJ-MM-TT» |

This round is built after round 47, which makes the «Wann» heading, and round 45, whose
note script reads these inputs.

## 4. The builder check (Rulings 782–796)

A read-only check against Django 5.2 and the code. Where these rulings differ from §2,
they win.

- **Ruling 782 — subclass the admin widget, not Django's plain one.**
  - `NativeSplitDateTime` subclasses `AdminSplitDateTime`. Its `__init__` calls
    `forms.MultiWidget.__init__(self, [date_widget, time_widget], attrs)`.
  - That keeps:
    - `NamedFieldsMixin`'s `isinstance` check, which names the boxes «Beginn, Datum»
      and so on (pinned by `tests/test_admin_labels.py`);
    - the «Datum:» and «Zeit:» text, which only `AdminSplitDateTime.get_context`
      supplies;
    - Django's template;
    - the ids `id_starts_at_0` and `id_starts_at_1`.
  - Ruling 755's «labels stay with their `for`» was wrong. Django's template prints the
    words without `<label for>`, and the boxes' names come from the mixin's
    `aria-label`. That stays as it is.
- **Ruling 783 — where it is set.**
  - `SessionAdminForm.Meta.widgets` for `starts_at` and `ends_at`. That wins over
    `formfield_overrides` and touches no other page.
  - The Appearance editor's notice dates keep `vDateField` and DateTimeShortcuts, which
    `tests/test_club_notice.py` pins.
  - A test checks that the session add and change pages' media no longer list
    `calendar.js` or `DateTimeShortcuts.js`, and still list `core.js`.
- **Ruling 784 — seconds: show them, nothing else.** Replaces Ruling 756's
  `has_changed` override.
  - Django already drops microseconds from a form's initial values
    (`get_initial_for_field`, because `SplitDateTimeWidget.supports_microseconds` is
    False). So microseconds never made a change.
  - The real risk is the new format: a stored `09:00:30` shown as `09:00` and posted
    back would be a change, and `save_related` would email every family.
  - So the time box is a `TimeInput` subclass whose `format_value` writes `%H:%M:%S`
    when the value has seconds, else `%H:%M`. Its `get_context` sets `step="1"` for such
    a value, else `step="60"`.
  - `step="1"` is also needed because a `step=60` box holding `09:00:30` fails the
    browser's own check and blocks Save.
  - `_change_note` already formats its `data-saved-*` baselines through
    `widget.widgets[1].format_value`, so they follow. Round 45's script already treats
    `09:00` and `09:00:00` as equal.
  - **Tests**, each through `mail.outbox`: an unchanged re-save of a value with seconds,
    one in whole minutes, and one with microseconds. Each has `changed_data == []` and
    sends nothing.
  - The test factory keeps seconds in its times, so many existing pages will render
    `step="1"`. That is correct.
- **Ruling 785 — literals that move.** `tests/test_copy_session.py`: `value="09:30:00"` →
  `"09:30"`, `ends_at_1 value="11:00:00"` → `"11:00"`, `value="15:00:00"` → `"15:00"`.
  The ISO dates there stay. A copy's untouched bound POST still has no change; this is
  pinned.
- **Ruling 786 — where «Dauer» and the live region come from.**
  - `ends_at` gets `NativeSplitDateTimeEnd(NativeSplitDateTime)` with its own template.
    That template includes Django's `admin/widgets/split_datetime.html`, then adds:
    - `<div class="durations" role="group" aria-labelledby="id_ends_at_duration_label"
      hidden>` with `<span id="id_ends_at_duration_label">Dauer:</span>` and the four
      buttons;
    - `<p class="dates-said" role="status" aria-live="polite"></p>`, always in the DOM
      and empty.
  - The widget's `get_context` puts the three sentences into `data-moved`, `data-set`
    and `data-first` on the group. Each has `{date}` and `{time}` placeholders and is
    translated.
  - The buttons carry `data-minutes="60|90|120|180"`. They have no `aria-describedby`,
    because the group's label already gives the context.
- **Ruling 787 — «the end follows» by the last value, not the value at focus.**
  - A native date box fires `input` for each valid intermediate date while a year is
    being typed, so a value fixed at `focusin` would strand the end.
  - The rule, on each `input`/`change` of the start date while it holds a valid date:
    `if (!endDate.value || endDate.value === last) endDate.value = start.value;
    last = start.value`.
  - `last` starts as the start date's value on load.
  - With an empty or invalid start nothing happens.
  - «Empty» means the end **date** box.
- **Ruling 788 — events bubble.** Every `input` and `change` the script dispatches is
  `new Event(type, {bubbles: true})`, because round 45's note listens on `document`. A
  test checks the script text for `bubbles`.
- **Ruling 789 — the browser check, corrected.**
  - A duration tap changes only the end. The note shows only for a new start or place,
    and families are told only about those, so a duration tap alone shows no note and
    sends no email. Both are checked.
  - Changing the start date (which moves a same-day end) shows the note. That is the
    round 45 check here.
- **Ruling 790 — arithmetic on the clock's own numbers.**
  - The script adds minutes with `Date.UTC(y, m - 1, d, h, min)` and reads back with
    `getUTC*`. So neither the device's time zone nor a clock-change night shifts it.
  - Across the club's own clock change, «3 Std.» is wall-clock time. The server's «end
    after start» check still applies.
  - `[hidden]` gets `display: none !important` for `.durations`, as round 45 did for
    `.change-note`.
- **Ruling 791 — the cap is 2800 bytes**, not 1500. It covers following, the four
  buttons with date and time arithmetic, the live region with its three sentences,
  unhiding and bubbling.
- **Ruling 792 — the live region's date.** The date is written with
  `toLocaleDateString(document.documentElement.lang, {day: "numeric", month: "long",
  year: "numeric"})`, «21. Dezember 2026», in the page's language. It is not claimed to
  match the box, which follows the browser's locale.
- **Ruling 793 — styling, in the change form's own `<style>`.**
  - Django styles neither `type="date"` nor `type="time"`. Both inputs get Django's
    text-input look:
    - `border: 1px solid var(--border-color)`;
    - `background: var(--body-bg)`;
    - `color: var(--body-fg)`;
    - `border-radius: 4px`;
    - `padding: 5px 6px`;
    - `min-height: 44px`;
    - `box-sizing: border-box`.
  - Widths: date `11rem`, time `8.5rem` (room for seconds and the clock icon).
  - The duration buttons use the admin's `.button` look at 44 px.
  - The live region uses `var(--body-quiet-color)`.
  - Focus keeps the admin's own outline.
- **Ruling 794 — Ruling 757 shrinks.**
  - A `type="date"` box ignores `placeholder`, so there is none.
  - One test posts German-format text («21.12.2026») and sees it saved, because the
    input formats still accept it.
- **Ruling 795 — the time-zone line.**
  - Round 47 has no fieldset description, so this round adds one to «Wann» in
    `get_fieldsets`, for editors and viewers.
  - The text is «Alle Zeiten in der Zeit des Vereins (%(place)s).». `place` is the last
    part of `settings.TIME_ZONE` with underscores as spaces: «Zurich», «New York».
  - Django's own warning goes because its script goes, as Ruling 755 said.
- **Ruling 796 — words, updated.** Replaces §3's zone line and placeholder.

  | English | German |
  |---|---|
  | All times are in the club's time (%(place)s). | «Alle Zeiten in der Zeit des Vereins (%(place)s).» |
  | The end is now on {date}. | «Das Ende ist jetzt am {date}.» |
  | End: {date}, {time} | «Ende: {date}, {time}» |
  | Enter the start first. | «Zuerst den Beginn eintragen.» |

  «JJJJ-MM-TT» is not used.

## 5. The second builder check (Rulings 950–959)

Rounds 45, 47 and 50 landed after §4. A second read-only check read §2 and §4 against
the code at 7e96f87. Where these rulings differ from §2 or §4, they win.

- **Ruling 950 — «Dauer» and the live region sit in the end box's own widget.**
  - Django 5.2 wraps a one-field row in a `flex-container`, so §4's «Django's template,
    then a div» would sit beside the boxes on a wide screen.
  - `NativeSplitDateTimeEnd.template_name` is
    `signups/templates/signups/widgets/split_datetime_end.html` (beside
    `category_boxes.html`). It wraps everything in one `<div class="when-box">`:
    Django's `admin/widgets/split_datetime.html`, then the group, then the live region.
    Django's template already breaks between date and time, so the boxes stack.
  - Round 47's card shows the saved session. The script never touches it.
- **Ruling 951 — a new script, `signups/static/signups/admin-dates.js`, cap 2800 bytes
  (Ruling 791 stands).**
  - `admin-change-note.js` stays as it is, 1495 of 1500 bytes, and is still linked only
    with a note. Its tests do not change.
  - The new script is linked in the session change template's `extrahead`, after the
    others, with `defer`, only when the form has an editable `ends_at`: on the add
    page, a copy's add page and the change page; not for a viewer, not on the list.
  - A test pins the cap, `defer`, the tag's count on each page and `bubbles` in the
    text.
- **Ruling 952 — with round 45's note.** The note script listens on `document` and
  re-checks after a `setTimeout`, so the new script's bubbling events reach it. The new
  script sets `.value`, then dispatches, and only on the end boxes. The note's
  baselines are now ISO dates and `HH:MM` in every language; its parser takes both.
- **Ruling 953 — widgets in `SessionAdminForm.Meta.widgets` (Ruling 783 confirmed).**
  `NamedFieldsMixin` still names the boxes («Beginn, Datum»). The sign-up inline has no
  dates, so `calendar.js` and `DateTimeShortcuts.js` leave the session pages; `core.js`
  and `jsi18n` stay.
- **Ruling 954 — the Appearance editor's notice and plan dates keep Django's widget.**
  `tests/test_club_notice.py` and `tests/test_look_for_a_season.py` pass unchanged as
  the proof.
- **Ruling 955 — the time-zone line (amends Ruling 795).**
  - A `description` on the «Wann» fieldset, for editors and viewers, built with
    `format_html` (Django prints it with `|safe`).
  - The place: for the club's own zone, a translatable name,
    `pgettext_lazy("time zone", "Zurich")` for `Europe/Zurich` («Zürich»), from a small
    dict of zone → name. Any other zone falls back to its last part with underscores as
    spaces («New York»).
- **Ruling 956 — a copy's add page.** The copied start and end come back as the ISO
  date and `HH:MM` (with seconds and `step="1"` only when stored with seconds). The copy
  still has no changed fields. The script's `last` starts at the start's value, so a
  same-day copy's end follows and a stay over several days does not.
- **Ruling 957 — a duration tap writes `HH:MM`** from the start's hours and minutes,
  dropping any seconds, and leaves the end box's `step` alone. It changes only
  `ends_at`, which tells no one (Ruling 789).
- **Ruling 958 — words (replaces §4's table).** English msgids only in the build; the
  main session adds the German and proves it red first.

  | English | German |
  |---|---|
  | All times are local time in %(place)s. | «Alle Zeiten sind Ortszeit %(place)s.» |
  | Zurich (msgctxt "time zone") | «Zürich» |
  | Duration: | «Dauer:» |
  | 1 h / 1½ h / 2 h / 3 h | «1 Std.» / «1½ Std.» / «2 Std.» / «3 Std.» |
  | The end is now on {date}. | «Das Ende ist jetzt am {date}.» |
  | End: {date}, {time} | «Ende: {date}, {time}» |
  | Enter the start first. | «Zuerst den Beginn eintragen.» |

  «When» and the boxes' names («{field}, date», «{field}, time») exist already.
- **Ruling 959 — style in the change form's own `<style>`**, not the capped
  `admin-glance.css`: Ruling 793's look for both boxes at 44 px, date `11rem`, time
  `8.5rem`, and `.durations[hidden]{display:none!important}`.

Tests to expect to re-pin, in literals only: `tests/test_copy_session.py` (the three
times of Ruling 785). Must pass unchanged: `tests/test_admin_labels.py`,
`tests/test_club_notice.py`, `tests/test_look_for_a_season.py`, round 45's note tests in
`tests/test_tell_families.py`, `tests/test_session_at_a_glance.py`, and the field-order
tests of categories, spotlight and the map link.
