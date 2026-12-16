# Round 24: categories (first called topics) — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

A family centre runs very different sessions side by side: a baby massage
course, a toddler gym, a lantern workshop for school children, a parents'
evening. On the home page they appear in one list by date. A parent of a
one-year-old scrolls past everything for older children to find the two
sessions that fit. Organisers ask "can families see only what is for them?"

Research:
- Filter chips that are links cannot use `aria-pressed`; their applied state
  should be conveyed in text as well
  ([eBay Evo: filter chip accessibility](https://opensource.ebay.com/evo-web/components/filter-chip/accessibility)).
- The selected state must never rest on colour alone; a check mark or
  similar cue goes with the filled style
  ([Toyota design system: chip accessibility](https://dx-playbook-prev.toyota-europe.com/cds/components/chip-pages/accessibility/)).
- Related chips belong in a labelled group
  ([same source](https://dx-playbook-prev.toyota-europe.com/cds/components/chip-pages/accessibility/)).

Our chips are links to a filtered page (shareable, the back button works,
no JavaScript), so the chosen one carries `aria-current="page"` (it is the
page being shown) plus a check mark.

## 2. What families see

When the coming sessions carry at least two different topics, the home page
shows a row **Topics: All · Babies · Toddlers · School children ·
Parents** above the list. Choosing one shows only its sessions, under the
same month headings; **All** shows everything again. Each session card and
session page names its topics in small quiet labels. Clubs that do not use
topics see no change.

## 3. Rulings

- **Ruling 221 — the model.** `Topic`: `name` (max 40, unique), `slug`
  (unique, made from the name, never edited by hand; a clash gets `-2`,
  `-3`), `order` (small integer, default 0). Ordered by `order`, then name.
  `Session.topics`: many-to-many, optional. Topics are the club's own words;
  none exist after install.
- **Ruling 222 — the organiser.** **Sessions → Topics** in the admin: a list
  with the name and order editable in the list, and how many coming sessions
  use each. On the session form, **Topics** is a set of checkboxes below the
  place, with a link "Edit topics" (shown with add permission for topics).
  Deleting a topic removes it from its sessions, nothing else.
- **Ruling 223 — the filter row.** On the home page only, when the coming
  sessions (the ones the home page lists) use at least two different topics.
  A `<nav aria-label="Topics">` with links: **All**, then each topic in use,
  in topic order. The chosen one has `aria-current="page"`, a filled style
  and a check mark (not colour alone). The row wraps on narrow screens
  (no sideways scrolling). Links are `?topic=<slug>`; no JavaScript.
- **Ruling 224 — the filtered list.** `?topic=<slug>` lists only sessions
  with that topic; month headings and everything else as before. A topic no
  coming session uses gives the empty state "No sessions on this topic right
  now." with a link **Show all sessions**. An unknown slug shows all sessions
  with no chip chosen (an old link never ends in an error). The page title
  gains the topic ("Toddlers – Club"), and the filtered page carries
  `<link rel="canonical">` to the home page and `noindex`.
- **Ruling 225 — labels on sessions.** Cards on the home page and the session
  page show the session's topics as small neutral labels (text in the muted
  colour on a quiet outline, the club's corners), after the date and time
  lines; at most three on a card, then "+N". Not links (the filter row is the
  one way to filter; it avoids many small tap targets).
- **Ruling 226 — elsewhere.** Copying a session (round 19) copies its topics.
  The demo gives its examples topics ("Kleinkinder", "Schulkinder", "Ganze
  Familie") and **Remove examples** leaves topics in place only if a real
  session uses them, else removes those it created. The programme, emails,
  posters, share pictures, link cards and calendar feeds are unchanged.
- **Ruling 227 — cost.** The home page loads topics with one extra query
  (`prefetch_related`), filtered or not.

## 4. Translations (German)

| English | German |
|---|---|
| Topic / Topics | Thema / Themen |
| Topics (filter row label) | Themen |
| All | Alle |
| No sessions on this topic right now. | Zu diesem Thema sind gerade keine Anlässe geplant. |
| Show all sessions | Alle Anlässe anzeigen |
| Edit topics | Themen bearbeiten |
| +%(n)s | +%(n)s |
| Coming sessions | Kommende Anlässe |
| Order | Reihenfolge |

## 5. Tests (high level)

- Model: slug from name, clash suffixes, ordering, unique name.
- Admin: topic list with counts and inline order; checkboxes on the session
  form; the "Edit topics" link by permission.
- Home: no row with fewer than two topics in use; the row's links, order,
  `aria-current`, check mark; filtered list; empty state; unknown slug;
  title, canonical and noindex on filtered pages; query count unchanged by
  the number of sessions or topics.
- Labels on cards (max three, "+N") and on the session page.
- Copy copies topics; demo and Remove examples as Ruling 226.
- German.
- Browser: axe on the home page with and without a chosen topic, light and
  dark, 375 px.

## 6. Out of scope

Topic colours or icons; several topics chosen at once; filtering the
calendar feed, the programme or the admin list by topic (the admin list may
get a plain list filter, which Django gives for free, if the builder finds it
costs one line).

## 7. Merge order

Round 22 adds `signups/migrations/0008_sessionnote.py`; this round's
migration is `0009_category.py` on top of it and is written only after round
22 is on the working branch.

## 8. Builder check (binding over §1–§6)

A read-only builder check at c9657a0 found the points below. Where they
differ from earlier sections, this section wins.

**Ruling 228 — the word.** "Thema" fits "Basteln" but not "Babys" or
"Eltern", which are audiences. The organiser's word for both is
**Kategorie**. The English text says **Category / Categories** and the code
says the same, so the model, the query parameter and the files match what
people read: model `Category`, field `Session.categories`, parameter
`?category=<slug>`, helper module `signups/categories.py`, partials
`_category_row.html` and `_category_labels.html`, tests
`tests/test_categories*.py`. Wherever §1–§6 say topic, read category.

8.1 **Migration.** `signups/migrations/0009_category.py`, depending on
`("signups", "0008_sessionnote")`; generated after round 22 is merged.

8.2 **The list stays one query plus one.** Filtering in SQL would add a join
to the annotated sum in `upcoming_sessions` (views.py) and make "categories
in use" depend on the filter. So: `upcoming_sessions` gains
`.prefetch_related("categories")` (runs after any slice, so the editor
preview's `limit=3` still works). The home view always loads the full,
unfiltered list; categories in use are collected from the prefetched
`session.categories.all()` (category order, no duplicates); the filter is
applied in Python on the slug. The view reads `request.GET.get("category",
"")` (a repeated parameter takes the last value; other parameters are
ignored). The helpers live in `signups/categories.py`; `home` changes by a
few lines.

8.3 **Ruling 224 and Ruling 227 together.** Binding order:
- Fewer than two categories in use: `?category` is ignored entirely. No row,
  all sessions, no extra query.
- The slug is in use: filter by it.
- Otherwise one `Category.objects.filter(slug=…).exists()`. True: the empty
  state with **Show all sessions**, and the row. False: all sessions,
  **All** current.
Ruling 227 now reads: one extra query for the prefetch; a second only when
the chosen slug is not in use.

8.4 **Existing test.** `tests/test_preview_home.py` counts queries whose SQL
contains `signups_session`; the prefetch's `signups_session_categories`
matches too. Match `FROM "signups_session"` instead and expect one more query
in total. The preview keeps the prefetch, so its cards show labels.

8.5 **Query count.** New `test_home_query_count_does_not_grow`: warm up, then
1 session with 1 category against 10 sessions with 5 categories and 3 shown
chips give equal counts, with and without `?category=`; exactly one captured
query contains `signups_session_categories`.

8.6 **No canonical, no new noindex.** `base.html` already sends `noindex` on
every page and `og:url` already drops the query string. Ruling 224's last
sentence is dropped; `base.html` and `_meta.html` stay untouched (round 20
edits `_meta.html`). Only `{% block title %}` in `home.html` changes:
"Kleinkinder – <club>", as `session_detail.html` does, for a known slug
only. The language switch keeps `?category` already.

8.7 **Slugs.** Set on first save, never changed on rename (shared links keep
working). `slugify(name)`; empty result (e.g. "???") gives `category`; a
clash gets `-2`, `-3`, with the base cut so the suffix fits; retry on
`IntegrityError`. `slug` is `SlugField(max_length=50, unique=True,
editable=False)`. `name` max 40, unique ignoring case
(`UniqueConstraint(Lower("name"))`, with a friendly form error). Meta
`ordering = ["order", "name"]`, verbose names "category"/"categories".

8.8 **Demo and Remove examples.** `Category.is_example =
BooleanField(default=False, editable=False)`. `create_examples` uses
`get_or_create` by translated name (`_()` msgids "Toddlers" →
"Kleinkinder", "School children" → "Schulkinder", "Whole family" → "Ganze
Familie"; the demo runs under `settings.LANGUAGE_CODE`) and sets the flag
only when it created the row. Gym → Toddlers + Whole family; forest → Whole
family; lantern → School children (three in use, so the demo shows the row).
`remove_all_examples` deletes, in the same transaction after the sessions,
`Category.objects.filter(is_example=True, sessions__isnull=True)`; its return
value is unchanged. Tests: a category not marked is kept; an example
category a real session uses is kept.

8.9 **Copy.** `_copied_values` (admin.py) adds `values["categories"] =
list(source.categories.values_list("pk", flat=True))`. Update the exact
`initial == {…}` assertion in `tests/test_copy_session.py` (it gains
`"categories": []`); add a copy test with two categories, and one that an
unchanged copy POST does not list `categories` in `changed_data`.

8.10 **Admin.**
- `"categories"` goes after `"map_link"` in `session_fields`.
- `formfield_for_manytomany` gives `CheckboxSelectMultiple` with
  `can_add_related = False` (Django's "+" popup does not update checkboxes),
  and help text with the link **Edit categories** only when the user has
  `signups.add_category`. `change_form.html` is not touched (round 22 edits
  it).
- `CategoryAdmin`: `list_display = ["name", "order", "coming_sessions"]`,
  `list_editable = ["order"]` (the name is edited on its form; Ruling 222
  said name and order). The count is `Count("sessions", filter=Q(ends_at ≥
  now, not cancelled), distinct=True)`, the home page's definition. It sits
  under the app "Sign-ups" in Django's order ("Sessions → Topics" was
  wrong).
- `SessionAdmin.list_filter` gains `"categories"` (one line).
- Permissions: organisers get the new ones through their usual group; the
  app grants no permissions in code.

8.11 **Labels.** Not `.chip` (bold status pills in `.session-text .chips`).
A separate `<ul class="categories" role="list">` after the meta lines and
before `.chips`, each `<li class="category-label">`: normal weight,
`--muted` text on `--bg`, 1px `--border` ring, `var(--radius)` corners
(about 5.6:1 light, more in dark; the ring at least 3:1). A card shows three,
then `<li>+N<span class="visually-hidden"> … more</span></li>` with a
translatable plural ("%(n)s more" → "%(n)s weitere"; use the class the site
already has for hidden text). Plain text: the card is already one link. One
partial `_category_labels.html` serves the card and the session page (one
include line in `session_detail.html` after the date lines, reading
`session.categories.all()`; the `session_detail` view is not touched, round
20 edits it).

8.12 **Filter row.** `<nav aria-label="Categories"><ul role="list">` of
links; `aria-current="page"` only on the chosen one, with
`icons/check.svg` (`aria-hidden`) and a filled style; class `.category-chip`
(not a clickable `.chip`), `display:inline-flex`, `min-height:44px` like
`.cal-link`, the row wraps. Global `:focus-visible` already applies. Not
rendered in the editor preview (`preview_mode`; the preview is `inert`), and
the template defaults to no row when the variables are missing. There is no
visible "Categories:" label, only the `aria-label`.

8.13 **German.** Replaces the §4 table:

| English | German |
|---|---|
| category / categories (model) | Kategorie / Kategorien |
| Categories (nav label) | Kategorien |
| All | Alle |
| No sessions in this category right now. | In dieser Kategorie sind gerade keine Anlässe geplant. |
| Show all sessions | Alle Anlässe anzeigen |
| Edit categories | Kategorien bearbeiten |
| %(n)s more (plural) | %(n)s weitere |
| Coming sessions (admin column) | Kommende Anlässe |
| Order | Reihenfolge |
| Toddlers / School children / Whole family (demo) | Kleinkinder / Schulkinder / Ganze Familie |

New `tests/test_german_round24.py` (controller).

8.14 **Tests.** The repo has no browser harness; axe runs in the
controller's browser check, not in the suite. Binding names
(`tests/test_categories.py`, `tests/test_categories_home.py`,
`tests/test_categories_admin.py`):
`test_slug_from_name_and_clash_suffixes` ("Für Eltern" → `fur-eltern`, a
second `-2`, "???" → `category`), `test_slug_survives_rename`,
`test_name_unique_ignoring_case`, `test_ordering_by_order_then_name`,
`test_deleting_a_category_keeps_sessions`,
`test_row_hidden_with_one_category_in_use` (cancelled and past sessions do
not count), `test_row_lists_all_then_categories_in_order`,
`test_chosen_chip_has_aria_current_and_check` (exactly one
`aria-current="page"`; "All" carries it without a parameter),
`test_filter_keeps_month_headings`,
`test_known_unused_category_gives_empty_state`,
`test_unknown_or_odd_slug_shows_all_without_error` (`nope`, `%00`,
`<script>`, 500 × `a`, repeated parameter, extra parameter → 200),
`test_title_has_category`, `test_category_ignored_with_one_in_use`,
`test_labels_max_three_plus_n`, `test_labels_on_session_page`,
`test_home_query_count_does_not_grow`,
`test_admin_list_counts_coming_sessions_only`,
`test_admin_order_editable_in_list`,
`test_session_form_shows_checkboxes_and_edit_link_by_permission`,
`test_copy_takes_categories`, `test_copy_unchanged_categories_not_changed`,
`test_demo_categories_and_remove`, and one smoke test that the `.ics` feed
is unchanged.

8.15 **Where the edits go** (rounds 20–23 run in parallel):
- `models.py`: `Session.categories` after the `is_example` line; `Category`
  between `Session` and `Signup` (round 22 appends `SessionNote`).
- `admin.py`: `session_fields`, `_copied_values`, one new
  `formfield_for_manytomany`, `CategoryAdmin` at the end. Not `get_urls` or
  `render_change_form` (rounds 21 and 22).
- `views.py`: only `upcoming_sessions` and `home` (round 20 edits
  `session_detail` and adds a view).
- `site.css`: one block `/* Categories (round 24) */` right after the
  `.session-text .chips` rule (round 23's block sits before the print
  section).
- Templates: `home.html` (row, title block, labels include) and one include
  line in `session_detail.html`.

## 9. Final review rulings (291–300)

The final review said "ship after fixes". Decided:

- **Ruling 291 — one name, whatever its letters.**
  - SQLite's `LOWER()` folds only A–Z, so "Ältere Kinder" and "ältere kinder" could
    both exist.
  - A new field `name_key`: the name NFC-normalised, its runs of whitespace collapsed
    and trimmed, then `casefold()`. It is unique, not editable, and set in `save()`.
  - `clean()` compares `name_key`, and the database constraint moves to it.
  - The `Lower("name")` constraint goes. Migration `0009_category` is already on the
    branch and in check databases, so it is not edited. A new migration
    `0011_category_name_key` adds the field nullable, fills it, gives a later duplicate
    the key `<key>#<pk>` (so no data is lost; an organiser can merge by hand), then makes
    it unique and drops the old constraint.
  - `demo._category` looks up by `name_key`.
- **Ruling 292 — a new category without leaving the form.**
  - The session form gets an optional text field **New category** under the
    checkboxes, for users who may add categories. On save it creates the category, or
    reuses the one with the same `name_key`, and ticks it.
  - The **Edit categories** link stays for renaming and ordering. It opens in a new tab
    (`target="_blank" rel="noopener"`), its text says so ("Edit categories (opens in a
    new tab)"), and it shows only to users who may view or change categories.
  - An invalid new name (too long, or blank after trimming) is a field error on that
    field. The rest of the form keeps its values.
- **Ruling 293 — deleting a category in use.**
  - The confirmation page does not list the link rows ("Session-category-Beziehung").
    It says "It is removed from %(n)s session; the session stays." /
    "It is removed from %(n)s sessions; the sessions stay."
  - Done with `get_deleted_objects`, dropping the through-model entries and adding the
    line.
- **Ruling 294 — README.** Organisers need the permissions for sessions, sign-ups *and
  categories*.
- **Ruling 295 — ß.** Slugs map ß to "ss" before `slugify` ("Spaß am Basteln" becomes
  `spass-am-basteln`). Other letters stay as §8.14 fixes them.
- **Ruling 296 — order on screen.**
  - The home row and the session labels sort in Python by (`order`, folded name). The
    folded name is the name with accents stripped, then casefolded, using the helper
    `signups/attendance.py` already has. Labels use the prefetched list and cost no
    query.
  - The admin list keeps the database order.
- **Ruling 297 — labels look (later).** Changing how the labels look (one quiet fact row
  with a tag icon, instead of outlined pills) waits until round 25's cards are on the
  branch, because both draw the labels. It is recorded for the design wave after round
  25.
- **Ruling 298 — forced colours.** In `@media (forced-colors: active)` the chosen chip's
  border is 2px. Cheap, and the check mark already tells it apart.
- **Ruling 299 — Remove examples.**
  - The confirmation text adds "Example categories no session uses go too."
  - Deleting categories requires `delete_category`; without it they stay.
  - Example categories that stay (a real session uses them) lose the example mark.
- **Ruling 300 — the checkbox group in the admin.**
  - The checkboxes sit in a `role="group"` labelled by the field label.
  - Their `aria-describedby` points at an element that exists (the help gets the id
    the widget refers to, or the attribute is dropped).
- **Not changed.** The session list's filter sidebar (review M7) stays: it is Django's
  standard and folds away on narrow screens. The CSS budget is handled by the rounds
  that add CSS.

## 10. Ruling 297 settled: the labels as a fact line

Round 25's cards and the review of the categories show the outlined label pills next to
the outlined "Example" chip and the status chips: three kinds of rounded boxes under one
name. The labels are facts about a session, like its time and place, so they now look
like those lines.

- In the list and the cards, the labels are one line after the place: a tag icon (in the
  icon column, muted, like the clock and the pin), then the names separated by a middle
  dot, in the muted text colour, without border or fill. The line wraps like any text.
- On the session page the line is a row of the facts list (`<dt class="vh">` "Categories"
  and a `<dd>` with the tag icon), after the place and the fee, so it lines up with the
  clock and the pin next to the date tile. The confirm and manage pages, which share the
  facts, show no categories, as before.
- The names keep `role="list"` / `role="listitem"`, so screen readers still count them;
  the dot is CSS generated content with empty alternative text (`content: "·" / ""`).
- The cards' "+2" stays the last item, after a dot.
- The filter row's chips above the list do not change: they are controls, not facts.
