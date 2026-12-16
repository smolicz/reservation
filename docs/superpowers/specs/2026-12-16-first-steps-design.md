# Round 17: first steps — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

A new organiser logs in to an installation that `manage.py demo` filled
with a sample club week. The start page shows "Coming up" (the examples)
and Django's model list. Nothing says what to do first, and one step is
impossible from the admin: **the examples cannot be removed there.**
`SessionAdmin.has_delete_permission` refuses sessions with sign-ups (a
guard for real data), and every example but one has sample sign-ups; only
`manage.py demo --remove` deletes them. An organiser testing the app on
their own will not find a shell command.

Research (vendor guides, so as patterns, not standards):
- Keep a setup list short and measurable; average checklist completion is
  low, and long lists lose people
  ([ProductLed](https://productled.com/blog/5-best-practices-for-better-saas-user-onboarding),
  [Userpilot](https://userpilot.com/blog/user-onboarding-checklist-tips/)).
- Show progress visibly; let people leave the list
  ([Jotform](https://jotform.com/blog/saas-onboarding-checklist)).
- Steps should check themselves from real data, not from a tick the user
  sets.

## 2. What organisers see

At the top of the start page, above "Coming up", a card **First steps**
with "2 of 4 done" and a thin progress bar, then the steps in order:

1. **Give the club its name** — "Appearance" link.
2. **Make it look like your club** (colour, logo, font) — "Appearance".
3. **Add your first session** — "Add session".
4. **Remove the examples** — a button "Remove examples" (only while
   example sessions exist).

A finished step shows a check mark and "Done" instead of its link. A
small "Hide these steps" button closes the card for this browser session.
When every step is done the card is gone for good.

"Remove examples" opens a confirmation page: "Remove the 5 example
sessions and their 9 sample sign-ups? The sample cover picture is removed
too." with "Yes, remove the examples" and "Cancel". After it, the start
page says "Removed 5 example sessions."

## 3. Rulings

- **Ruling 145 — who sees the card.** Users with both
  `theming.change_appearance` and `signups.add_session` (superusers have
  both). Others get the start page as before.
- **Ruling 146 — the steps check themselves.**
  1. *Name*: the saved appearance's `club_name.strip()` is not empty.
  2. *Look*: a logo exists, or any of the six look fields (round 16 `LOOK`)
     differs from the model field's default, or an `EarlierLook` exists.
  3. *First session*: a session with `is_example=False` exists (past,
     cancelled or future).
  4. *Examples*: listed only while a session with `is_example=True`
     exists; then it is not done. When no examples exist the step is not
     shown and the count is "of 3".
  The card is not shown when every listed step is done.
- **Ruling 147 — hiding.** "Hide these steps" is a POST (CSRF-protected)
  to an admin view that sets `request.session["first_steps_hidden"] =
  True` and redirects to the start page. No model field: the card comes
  back in a new browser session, which suits a list that ends by itself.
- **Ruling 148 — removing the examples.** A view on `SessionAdmin`
  (`remove-examples/`, name `signups_session_remove_examples`), wrapped
  in `admin_view`. Permission: the model-level
  `has_delete_permission(request)` (no object) — the per-session guard
  protects real sign-ups, examples are not real; plus
  `theming.change_appearance` when the sample cover would be removed (else
  the cover stays and the page says nothing about it). GET shows the
  confirmation with the counts (sessions, sign-ups) from one aggregate
  query each; POST calls `signups.demo.remove_all_examples()` and redirects
  to the start page with a success message ("Removed {n} example
  sessions." / singular). GET with no examples redirects to the start
  page with an info message ("There are no example sessions.").
- **Ruling 149 — the card's markup.** A `section.module.first-steps`
  with `aria-labelledby` its `h2`; the steps an `<ol>`; each done step
  carries a visually hidden "Done:" prefix plus a ✓ icon `aria-hidden`;
  the bar `aria-hidden` (the "2 of 4 done" text carries the meaning).
  Styles in the admin index's existing `<style>` block, reusing the
  "Coming up" bar look; admin colour variables only (works in the admin's
  dark theme).
- **Ruling 150 — cost.** The card costs at most four small queries
  (appearance from the cache, two `exists()` on sessions, one on
  EarlierLook); none when the user lacks the permissions or hid it.
- **Ruling 151 — the confirmation page** extends `admin/base_site.html`
  like Django's delete confirmation (breadcrumbs: Home › Sessions ›
  Remove examples), with the counts and both buttons; "Cancel" goes back
  to the start page.

## 4. Translations (German)

| English | German |
|---|---|
| First steps | Erste Schritte |
| %(done)s of %(total)s done | %(done)s von %(total)s erledigt |
| Give the club its name | Dem Verein einen Namen geben |
| Make it look like your club | Das Erscheinungsbild anpassen |
| Add your first session | Den ersten Anlass erfassen |
| Remove the examples | Die Beispiele entfernen |
| Done: | Erledigt: |
| Hide these steps | Diese Schritte ausblenden |
| Remove examples | Beispiele entfernen |
| Remove the %(sessions)s example sessions and their %(signups)s sample sign-ups? (plural forms) | %(sessions)s Beispiel-Anlässe und ihre %(signups)s Beispiel-Anmeldungen entfernen? |
| The sample cover picture is removed too. | Das Beispiel-Titelbild wird ebenfalls entfernt. |
| Yes, remove the examples | Ja, Beispiele entfernen |
| Removed %(n)s example session(s). | %(n)s Beispiel-Anlass/Anlässe entfernt. |
| There are no example sessions. | Es gibt keine Beispiel-Anlässe. |

(Existing msgids are reused where they exist: "Appearance", "Add
session", "Cancel".)

## 5. Tests (high level)

- Each step's done/not-done rule, the "of 3" case without examples, the
  card gone when all done, gone for users without the permissions, gone
  after "Hide" (and the hide view refuses GET).
- Query count for the card ≤ 4 (and 0 extra when hidden or not allowed).
- Remove examples: GET counts; POST removes sessions, sign-ups and the
  sample cover; a real session and a non-sample cover stay; messages;
  permission checks (no delete permission → 403; anonymous → login);
  GET without examples redirects with the info message.
- German: heading, progress, one step, the confirmation question; RED
  with the old catalogue.

## 8. Builder check amendments (binding; they win over earlier sections)

1. **Where.** A simple tag `first_steps(user, request)` in
   `signups/templatetags/organiser.py` (signups may import theming, not
   the reverse), markup in `signups/templates/admin/signups/_first_steps.html`,
   included in `theming/templates/admin/index.html` inside `#content-main`
   before the coming-up include. The tag returns None without both
   permissions (`user.has_perms([...])`), when
   `request.session.get("first_steps_hidden")`, or when every listed step
   is done; else `{"steps": [...], "done": n, "total": m}`.
2. **Look default.** Compare each of `theming.history.LOOK` with
   `Appearance._meta.get_field(name).default`, the accent with
   `normalize_hex` on both sides (a local helper; do not import
   theming.admin). A logo counts when `appearance.logo_type` is truthy
   (the cached appearance defers the blobs). The sample cover does not
   count as "looks like your club".
3. **Cost (Ruling 150 amended): at most two queries.** The appearance comes
   from the cache the theme context already filled; one query
   `set(Session.objects.values_list("is_example", flat=True).distinct())`
   answers steps 3 and 4; `EarlierLook.objects.exists()` only when the logo
   and the six fields did not decide step 2.
4. **Hide view.** In `SessionAdmin.get_urls`, before `super().get_urls()`:
   `first-steps/hide/` → `admin_view(require_POST(...))`, name
   `signups_first_steps_hide`, sets the flag, redirects to `admin:index`.
   The flag lasts until logout or session expiry (that is what "browser
   session" means here). Staff is enough to hide.
5. **Remove view.** `SessionAdmin.remove_examples_view` at
   `remove-examples/` (name `signups_session_remove_examples`), wrapped in
   `admin_view`; 403 (`PermissionDenied`) unless
   `self.has_delete_permission(request)` (obj None). Context from
   `self.admin_site.each_context(request)` plus `opts` and `title`;
   template `signups/templates/admin/signups/session/remove_examples.html`
   with an explicit breadcrumbs block (Home › Sessions › Remove examples).
   Messages with `ngettext` ("Removed %(n)d example session." / "…
   sessions.") and `messages.info("There are no example sessions.")`.
6. **Cover permission.** `remove_all_examples(*, cover: bool = True)`:
   the sample-cover branch runs only when `cover` is true (returns False
   otherwise). The view passes
   `cover=request.user.has_perm("theming.change_appearance")`; the page
   mentions the cover only when that is true and the saved appearance's
   `cover_is_sample` is set. The CLI keeps the default.
7. **Real sign-ups on examples.** Families can sign up on an example
   (only a notice warns them). The page therefore says "…and their
   %(signups)s sign-ups" (not "sample"), counted with one
   `Signup.objects.filter(session__is_example=True).count()`, lists the
   example sessions' titles, and adds a warning when any of those sign-ups
   has a non-empty email: "Some of these sign-ups have an email address and
   may come from real families. They are removed without an email."
8. **The stale hint.** `signups/templates/admin/signups/session/change_form.html`
   tells organisers to run `manage.py demo --remove`; replace it with a
   link to the remove view (for users with delete permission; others get
   no hint), and update `tests/test_demo.py::test_admin_change_form_hint`.
9. **Styles** use the admin variables the coming-up card uses
   (`--hairline-color`, `--border-color`, `--darkened-bg`,
   `--body-quiet-color`, `--primary`), scoped under `.first-steps`.
10. **Tests** follow tests/test_coming_up.py (`CaptureQueriesContext`,
    warm the permission cache with one request first; the card adds at
    most two queries over the hidden case), `staff_client` extended with
    `theming.change_appearance`, `make_session(is_example=True)`.

## 9. Review fixes

- **Ruling 155 — the examples step needs delete permission.** The "Remove
  the examples" step is part of the card only for users with
  `signups.delete_session`. Without it the card has three steps and goes
  away once those are done; the card never links to a page the user cannot
  open.
- **Ruling 156 — accessibility of the card.** The `<ol>` carries
  `role="list"` (list-style none drops list semantics in Safari/VoiceOver).
  Each step title has an id and its link has `aria-describedby` pointing at
  it, so link lists tell the two "Appearance" links apart. `.fs-sr` uses
  the standard visually-hidden pattern (`margin:-1px`, `white-space:nowrap`,
  `clip`), with `position:relative` on the `li`.
- **Ruling 157 — breadcrumb.** On the confirmation page "Sessions" is plain
  text, not a link, when the user can neither view nor change sessions.

## 10. After the browser check

**Ruling 171 — example addresses do not warn.** On the untouched demo the
confirmation page warned that the sign-ups "may come from real families",
because every demo sign-up has an address at example.org. Addresses at the
domains reserved for examples (RFC 2606: example.org, example.com,
example.net and the .example, .test and .invalid top-level domains, any
letter case) no longer count; any other address still raises the warning.
The browser check (Chrome, German, axe clean on the start page, the
confirmation page and the appearance page) removed the five demo sessions
and their 20 sign-ups and showed "5 Beispielanlässe entfernt."; the card
then read "2 von 3 erledigt".

## 11. Final review fixes

The final review found that the card could stay open for good, so it came back at every sign-in.

- **Ruling 191: the name step is done when setup already named the club.** A club named by
  `CLUB_NAME` in `.env` (any value other than the built-in "Verein") counts as named. The Appearance
  page shows that name as the club name field's placeholder, so a blank field visibly means "this name".
- **Ruling 192: the look step is done once the organiser has chosen.** Besides a changed look, a logo
  or an earlier look, an uploaded cover picture of the club's own (not the sample) or any save of the
  Appearance page in the admin counts. Keeping the default look is a choice too; one save says so. The
  admin log is read only when nothing cheaper decided.
- **Ruling 193: hiding says what happened.** "The first steps are hidden until you next sign in."
- **Ruling 194: the done tick and the progress bars use the link colour,** which the admin lightens in
  dark mode, so they stay visible there (measured at 3:1 or more for every preset).
- **Ruling 196: each "Appearance" link has its own name.** The link is labelled by itself and its step
  ("Appearance Give the club its name"), so a screen reader's list of links tells them apart.
- **Ruling 197: the remove page says "N sign-ups are removed too."** The old sentence's "with it/them"
  followed the sign-up count, not the session count.
