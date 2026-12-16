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
