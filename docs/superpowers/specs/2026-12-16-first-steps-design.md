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
