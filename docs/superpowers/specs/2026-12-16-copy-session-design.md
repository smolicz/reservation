# Round 19: copy a session — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Family clubs repeat their sessions: the playgroup every Wednesday, the
parent-and-child gym every fortnight, the lantern workshop every November.
Today an organiser retypes title, description, place, map link, fee and
capacity and uploads the picture again for each one. Mistakes creep in
(an old fee, a missing map link), and a picture is often skipped.

Research:
- Event tools copy an event into a new one whose date the organiser sets,
  and ask them to review the copy before it goes public
  ([Eventbrite: Copy your event](https://support.eventbrite.com/hc/it/articles/34862260044818-Copy-your-event)).
- Duplicates start as drafts; guides tell organisers to check date,
  location and price before publishing
  ([UW–Eau Claire: Duplicate an event](https://kb.uwec.edu/help/duplicate-an-event),
  [Kajabi: Duplicate an event](https://help.kajabi.com/articles/marketing/events/how-to-duplicate-an-event)).

The app has no drafts: a saved session is public at once. So the copy must
not be saved until the organiser has seen it.

## 2. What organisers see

On a session's change page, the object tools get **Copy**. In the start
page's "Coming up" list, each row's links get **Copy** too.

**Copy** opens the ordinary *Add session* form, already filled in from the
session, with a note at the top:

> Copy of «Spielgruppe Sonnenberg» (Wed 16 Dec). Check the date and the
> details, then save. The picture is copied too.

Nothing exists until the organiser saves. If they leave, nothing happened.

## 3. Rulings

- **Ruling 172 — a copy is a pre-filled add form.** URL:
  `/admin/signups/session/add/?copy_from=<pk>`. The source must exist and
  the user needs `signups.add_session` (the add view's own rule) and view
  or change permission on sessions; otherwise the add form opens empty
  (an unknown or forbidden `copy_from` is ignored, no error page).
- **Ruling 173 — what is copied.** Title (unchanged: the date tells the
  copies apart, and families read the title), description, place, map link,
  fee text, maximum number of people, sign-up cutoff, and the picture with
  its focus and description. Not copied: sign-ups and the waiting list,
  the cancelled state, the example flag, the public link (a new one is made),
  reminders sent.
- **Ruling 174 — the new date.** Same weekday, time and duration: the
  source's start plus whole weeks, the first such start that lies in the
  future. A session from last Wednesday becomes next Wednesday; one from
  last year becomes the next Wednesday from today. The organiser changes it
  when the rhythm is different.
- **Ruling 175 — the picture.** The add form says "The picture is copied
  too." with a small preview of it. On save, the source's picture (both
  sizes, focus, description) is copied to the new session in the same
  transaction, unless the organiser uploads another picture or ticks
  "remove picture" in the form. If the source's picture is deleted
  between opening and saving, the new session has no picture (no error).
- **Ruling 176 — entry points.** "Copy" in the change page's object tools
  (only for users who may add sessions; not on the add page itself) and in
  each "Coming up" row (same rule). Cancelled and example sessions can be
  copied too: the copy is neither.
- **Ruling 177 — after saving.** The admin's usual "added successfully"
  message and page; the new session's change page then shows its own share
  panel. No email is sent to anyone.

## 4. Translations (German)

| English | German |
|---|---|
| Copy | Kopieren |
| Copy of «%(title)s» (%(date)s). Check the date and the details, then save. | Kopie von «%(title)s» (%(date)s). Prüfen Sie Datum und Angaben, dann speichern Sie. |
| The picture is copied too. | Das Bild wird mitkopiert. |

## 5. Tests (high level)

- Initial values from `copy_from` (every copied field; none of the others);
  the date rule (last week → next week, last year → next matching weekday,
  a future source → one week later, DST change keeps the local time).
- Permissions: without add permission → 403 (the add view's own rule);
  with add but without view/change → the form opens empty; unknown pk → empty.
- Save: a new session with a new public link, no sign-ups; the picture is
  copied (bytes equal, focus and description equal); an uploaded picture
  wins; "remove picture" wins; a source picture deleted meanwhile → none.
- Entry points: "Copy" link on the change page and in "Coming up" for users
  who may add sessions, absent otherwise and on the add page.
- German strings (RED, then green).

## 6. Out of scope

Series ("every Wednesday until the summer holidays"), copying several
sessions at once, copying sign-ups.

## 8. Builder check amendments (binding; they win over earlier sections)

All code is in `signups/admin.py` unless stated. No model, migration or new URL.

**8.1 Carrying the source.** `copy_from` stays in the query string. The change form has no `action` when `form_url` is empty, so the POST goes to the same URL with `?copy_from=` intact (a failed save re-renders it, so the note stays). No hidden field, no new form field. Django's default `get_changeform_initial_data` ignores non-field keys. "Save and add another" redirects to the plain add URL: correct, it is not a copy.

**8.2 One lookup per request.** Add `SessionAdmin._copy_source(self, request) -> Session | None`:
- return None unless the path is the add view (`request.resolver_match.url_name == "signups_session_add"`) and `self.has_view_permission(request)` (true for view or change; the add permission is already enforced by `changeform_view`, which raises 403 first);
- take `request.GET.get("copy_from", "")`; accept only `re.fullmatch(r"[0-9]{1,18}", v)`; then `Session.objects.filter(pk=int(v)).first()`;
- cache on `request._copy_source` with a sentinel so a miss is also cached. Cost: 1 query, plus 1 for `_picture_of(source)` (bytes deferred). Bad, unknown or forbidden values give None: an empty form, no error.

Security: the title and date appear only after the view-or-change check. The Copy href is `{% url %}` plus an integer pk. There is no `next` and no redirect, so no open redirect. The preview image uses the source's public picture URL, which is already public.

**8.3 Initial values.** Override `get_changeform_initial_data(self, request)`:
```python
initial = super().get_changeform_initial_data(request)
initial.pop("copy_from", None)
src = self._copy_source(request)
if src is None: return initial
s = next_start(src.starts_at, timezone.now())
copied = {"title": ..., "description": ..., "place": ..., "map_link": ..., "fee_text": ...,
          "max_people": ..., "cutoff_hours": ..., "starts_at": s, "ends_at": s + (src.ends_at - src.starts_at)}
pic = _picture_of(src)
if pic: copied |= {"picture_description": pic.description, "picture_focus": pic.focus}
return {**copied, **initial}  # an explicit ?title= in the URL still wins
```
Form `initial` overrides the fields' own `initial`, so `SessionAdminForm.__init__` needs no change. Give the date fields as aware datetimes: `AdminSplitDateTime.decompress` runs `to_current_timezone`, so the boxes show Zurich time. Never copy `cancelled_at`, `is_example` or `public_id` (the model default makes a new one).

**8.4 Date rule (replaces Ruling 174's wording).** Ruling 174 says "the first start in the future", which would return an unchanged future source, yet section 5 says a future source moves one week. Binding rule: n is the smallest integer with n >= 1 and the new start strictly after `timezone.now()`. Put it in a pure function `next_start(source_start, now) -> datetime` (in `signups/copying.py`, unit-testable):
```python
local = timezone.localtime(source_start).replace(tzinfo=None)   # naive Zurich wall time
n = max(1, (timezone.localtime(now).replace(tzinfo=None) - local).days // 7)   # then n += 1 while make_aware(local + n weeks) <= now
new = timezone.make_aware(local + timedelta(weeks=n))
```
Adding weeks to the naive wall time keeps 10:00 local across a DST change; adding `timedelta` to a UTC value would shift it by an hour. `make_aware` with zoneinfo does not raise on a gap time. The end is `new + (ends_at - starts_at)`, an absolute duration, so a 2 h session stays 2 h. Test: a 10:00 Zurich source on 2026-10-24, copied on 2026-10-26, gives 2026-10-31 10:00 Zurich (DST ended 25 Oct).

**8.5 Form and fieldsets.**
- `get_form(self, request, obj=None, change=False, **kwargs)`: call super, then `form.copy_source = self._copy_source(request) if obj is None else None` on the freshly built class. In `SessionAdminForm.__init__`, if `copy_source` is set and the instance is new, set `self.instance._copy_picture = (source.public_id, _picture_of(source))`.
- `picture_previews(obj)`: when `obj.pk is None`, read `obj._copy_picture` and render with its public id and facts. `_picture_of` returns None for an unsaved session, so the helper must branch before calling it.
- `get_fieldsets`, for `obj is None` with a source picture: `["picture_previews", "picture_upload", "picture_description", "picture_focus", "remove_picture"]`. This is the only way "remove picture" exists on an add form (the spec assumes it does).
- `render_change_form`: `context["has_picture"]` must also be true for a copy with a picture, so the preview CSS and `admin-picture.js` load. Also set `context["copy_source"]` and `context["copy_has_picture"]`.

**8.6 Map link (gap in the spec).** Ruling 135's rule needs `instance.pk`, so on an add form it never fires. A copy with a new place would keep the old pin. In `clean()` replace `self.instance.pk and self.instance.map_link` with `(self.instance.map_link if self.instance.pk else self.initial.get("map_link"))`. `changed_data` compares against the copied initial, so "place changed, map link not" drops the link and shows the existing warning.

**8.7 Saving.** `changeform_view` already wraps the save in `transaction.atomic`, so the session insert and the picture copy are one transaction. `save_model` stays; extend `_save_picture_changes(session, form, source=None)`. After the existing `upload` and `remove_picture` branches (upload wins over remove, as today; both win over the copy), add a branch `elif source is not None and existing is None:` that does:
```python
src = SessionPicture.objects.filter(pk=source.pk).first()   # bytes loaded here only
if src: src.pk = None; src.session = session; src._state.adding = True
        src.description = description if description is not None else src.description
        src.focus = focus or src.focus; src.save(force_insert=True)
```
`updated_at` (auto_now) gives the new picture a fresh version URL. The organiser's edits to description and focus on the form win; if the fields are missing from the POST, the source's values are kept. A source picture deleted meanwhile gives `None`: no picture, no error. `save_model` passes `source=None if change else self._copy_source(request)`.

**8.8 Note on the add form.** In `change_form.html`, inside `form_top` after `block.super`:
```
{% if copy_source %}<p class="help copy-note" role="note">{% blocktranslate with title=copy_source.title date=copy_source.starts_at|date:"D, DATE_FORMAT" %}Copy of «{{ title }}» ({{ date }}). Check the date and the details, then save.{% endblocktranslate %}{% if copy_has_picture %} {% translate "The picture is copied too." %}{% endif %}</p>{% endif %}
```
The template auto-escapes the title, and the `date` filter converts to local time. The date format matches `_coming_up.html`. The two German msgids are the spec's table with `%(title)s` and `%(date)s`; split the picture sentence off as its own msgid (it is conditional). The `.po` and `.mo` are both tracked in `locale/de/LC_MESSAGES`: add "Copy" (Kopieren) and the two strings, then run compilemessages.

**8.9 "Copy" links.**
- `change_form.html`, in `object-tools-items`, after the attendance item and before `block.super`: `{% if original and change and perms.signups.add_session %}<li><a href="{% url 'admin:signups_session_add' %}?copy_from={{ original.pk }}">{% translate "Copy" %}</a></li>{% endif %}`. It shows for cancelled and example sessions; never on the add page.
- `_coming_up.html`, inside `cu-links`, after Attendance list: `{% if perms.signups.add_session %}<a href="{% url 'admin:signups_session_add' %}?copy_from={{ s.pk }}" aria-describedby="cu-title-{{ s.pk }}">{% translate "Copy" %}</a>{% endif %}`. The panel itself already needs view or change (`coming_up` tag returns None otherwise). No new queries.
- `test_row_links_say_which_session_they_belong_to` uses a regex alternation `(Share|Poster|Attendance list)` and `len(links) == 3`, so Copy does not break it. Extend it (add `Copy`, expect 4) rather than leaving the new link unpinned.

**8.10 Tests that may break.** Only ones pinning row-link or object-tools markup; none found beyond the row-link test in 8.9. Any German test counting untranslated msgids is red until the `.po` is updated.

**8.11 Spec corrections.** (a) Ruling 174 vs section 5: see 8.4. (b) "Sign-up cutoff" is `cutoff_hours`; Session has no "reminders sent". (c) "Remove picture" needs 8.5. (d) "View or change permission" is `has_view_permission`. (e) The note's date follows the active language. (f) A cancelled source copies normally; `cancelled_at` is never initialised.

## 9. Final review fixes (binding)

- **Ruling 235 — no duplicate by accident.** The proposed start skips any
  week in which a session with the same title (not cancelled) already starts
  at that moment; one query. The note then says the date was moved on
  because the earlier one is taken ("«…» gibt es am … schon; vorgeschlagen
  ist deshalb …"), so the organiser sees why.
- **Ruling 236 — the note stands out.** The copy note is an info box in the
  style of Django's message list, above the form, not grey help text.
- **Ruling 237 — "Copy session".** The object tools on the session page say
  "Copy session" ("Anlass kopieren"), which cannot be read as copying to the
  clipboard next to "Share". The short "Copy" stays in the coming-up rows,
  where it sits after the session's title and is described by it.
- **Ruling 238 — the end follows the clock.** The copy's end is worked out
  from the wall-clock end of the source, as the start is, so a stay over a
  clock change keeps its end time.
