# Round 51 plan: a look for a season

The spec is `docs/superpowers/specs/2026-12-16-look-for-a-season-design.md`. Its §4 (Rulings
831–841) wins wherever it differs from §2 and §3. Work test first: write a test, see it
fail for the right reason, then make it pass. Commit after each task, staging only your
own files by explicit path.

Run the tests of a task with
`DEBUG=1 .venv/bin/python -m pytest tests/<file> -q -p no:cacheprovider`. Run the whole
suite once, at the end (about eight minutes). Pages are German by default; a test that
reads English sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the model and the lookup (Rulings 808, 809, 831, 835, 839)

**Files:** `theming/models.py`, `theming/migrations/0021_plannedlook.py`, `theming/plans.py`
(new), `theming/apps.py` (signals), `tests/test_look_for_a_season.py` (new).

1. **The model.** Add `PlannedLook(StoredLook)` with:
   - `name` (`CharField(max_length=40)`);
   - `starts_on` and `ends_on` (`DateField`), `ends_on` with `db_index=True`;
   - `planned_at` (`DateTimeField(auto_now_add=True)`).

   Its Meta has:
   - `ordering = ["starts_on", "id"]`;
   - verbose names «planned look» / «planned looks»;
   - `CheckConstraint(condition=Q(ends_on__gte=F("starts_on")), name="plannedlook_ends_after_start")`.

   Generate the migration with `makemigrations theming` and check
   `makemigrations --check` is clean.
2. **The lookup, `theming/plans.py`:**
   - `PLANS_KEY = "theming.plans"`.
   - `_plans()`: the cached list of plans with `ends_on >= localdate()`, for
     `CACHE_SECONDS`, cached as `[]` when there are none. Use
     `cache.get(PLANS_KEY)`, and treat `None` as "not cached".
   - `plan_for(day)`: the first cached plan with `starts_on <= day <= ends_on`.
   - `planned(appearance)`:
     - with no plan for `timezone.localdate()`, return `appearance` itself;
     - otherwise return `copy.copy(appearance)` with each `LOOK` field set from the
       plan, plus `plan_stamp = (plan.id, plan.planned_at)`.

     Never set an attribute on the cached object.
   - `forget_plans()`: `cache.delete(PLANS_KEY)`.
   - The cached list can hold a plan that has ended since it was cached. `plan_for`
     decides by date, so this is harmless.
3. **The signals.** `post_save` and `post_delete` on `PlannedLook` call
   `transaction.on_commit(forget_plans)`. Connect them in `ThemingConfig.ready()`, or in
   `models.py` if the app has no `ready()`.
4. **Tests:**
   - the copy is independent of the saved style it came from (changing or deleting the
     style changes nothing);
   - the constraint refuses `ends_on < starts_on` at the database;
   - `planned()`:
     - returns the same object with no plan;
     - returns a copy with the plan's accent on the first and last day;
     - returns the club's own the day before and the day after;
     - across the Zurich midnight, using `at_zurich` from `tests/test_club_notice.py`,
       at 23:59:30 on the last day and 00:00:30 the day after;
   - the cached `Appearance.load()` object keeps its own accent after `planned()`;
   - with the list cached, `planned()` makes **zero** queries
     (`django_assert_num_queries(0)` or `CaptureQueriesContext`), with a plan and without;
   - saving or deleting a plan clears the key (`captureOnCommitCallbacks(execute=True)`).

## Task 2 — who wears it, and the versions (Rulings 810, 832, 833)

**Files:** `theming/theme.py`, `theming/context.py`, `signups/year.py`,
`tests/test_look_for_a_season.py`.

1. **`theme_from`:**
   - `base = version_of(appearance.updated_at)`;
   - the logo and cover URLs keep `base`;
   - `stamp = getattr(appearance, "plan_stamp", None)`;
   - `version = base` without a stamp; with one,
     `int(hashlib.sha256(f"{base}:{stamp[0]}:{version_of(stamp[1])}".encode()).hexdigest()[:13], 16)`;
   - `Theme(version=version, ...)`.
2. **Two themes:**
   - `current_theme()` becomes `theme_from(planned(Appearance.load()))`;
   - add `own_theme()` = `theme_from(Appearance.load())`.

   `club_name()` is unchanged.
3. **`theming/context.py`:** use `own_theme()` when `request.path` starts with
   `reverse("admin:index")`, else `current_theme()`. Compute the prefix once per call;
   `reverse` is cheap.
4. **`signups/year.py`:** the chart colours from `own_theme()`.

   Leave poster, programme, notes, messages, share picture, link card and the theming
   views on `current_theme()`: they are what families see (Ruling 833).
5. **Tests:**
   - during a plan:
     - the home page's inline CSS has the plan's accent;
     - the day after, the club's own;
     - the club's name and notice are unchanged;
   - an admin page during a plan has the club's own accent in its CSS (look at what
     `base_site.html` prints from `theme.admin_css`);
   - the manifest's `theme_color` is the plan's;
   - the logo and cover URLs are identical with and without a plan;
   - `Theme.version` equals `version_of(updated_at)` with no plan, differs with one,
     and differs between two plans;
   - a confirmation email rendered during a plan carries the plan's accent;
   - the zero-query midnight test in `tests/test_club_notice.py` still passes. Run it.

## Task 3 — the editor's planning fields (Rulings 813, 834, 836, 838, 841)

**Files:** `theming/forms.py`, `theming/admin.py`, `tests/test_look_for_a_season.py`, and
the pinned field lists in `tests/test_editor_sections.py` and `tests/test_own_styles.py`
(literals only).

1. **The four fields.** Declare them on `AppearanceForm`, beside `save_style_as`:
   - `plan_style`: a `ChoiceField(required=False)` with choices set in `__init__` from
     the styles the editor already reads. Keep the pinned two reads of the styles' names
     per page: pass the list in, do not query again.
   - `plan_from` and `plan_until`: `DateField(required=False, widget=AdminDateWidget)`,
     as `notice_until` has.
   - `remove_plans`: a `ModelMultipleChoiceField` over the plans of today and later,
     with the same `LabelWithId` bound field as `remove_styles`. Each label is the
     name, the days (Ruling 836), and «läuft jetzt» for today's.
2. **Validation, in `clean()`:**
   - all three or none («Choose a style, a first and a last day.»), on the first missing
     field;
   - last day before the first, on `plan_until`;
   - last day in the past, on `plan_until`;
   - the chosen style ticked in `remove_styles` in the same post («This style is being
     removed.»), on `plan_style`;
   - overlap with a kept plan (not ticked in `remove_plans`), naming it, on `plan_from`;
   - seven or more kept plans («Up to six plans. Remove one first.»), on `plan_style`.

   Hold the styles' lock (`_hold_the_styles()`) before counting, and count again in
   `save_plans()`, as `save_styles()` does (Ruling 525).
3. **`save_plans()`:**
   - delete the ticked plans and every plan whose `ends_on` is before today;
   - create the new plan from the style as it stands after `save_styles()`. If «save
     as» replaced it in this post, its new look is the one copied.
   - Return the name planned and the names removed.

   Call it in `AppearanceAdmin.save_model` (or wherever `save_styles` is called) right
   after `save_styles`. Add the messages «Plan “%(name)s” saved.» and «Plans removed:
   %(names)s.» in the same way as the styles' messages.
4. **The fieldsets.** In the «Your styles» section, after the styles' fields:
   - `plan_style`, `plan_from` and `plan_until` when at least one style exists;
   - `remove_plans` whenever a plan of today or later exists.

   This means the section also shows when no style is left but a plan is. The help text
   on `plan_style` is the sentence of Ruling 838 (in English: "The site shows this style
   on these days and then goes back to the look above by itself."). A viewer without the
   change permission sees none of them.
5. **The days formatter.** Add `days_of(plan)` in `theming/plans.py`:
   - one day: `date_format(day, "DATE_FORMAT")`;
   - otherwise: `f"{first} – {last}"`, each in `DATE_FORMAT`.
6. **Do not touch `appearance-admin.js`.** Its hash is pinned in four tests.
7. **Tests:**
   - each validation error, with its field;
   - a seventh refused, and refused when ticking one to remove frees nothing;
   - ticking one to remove makes room;
   - remove;
   - past plans pruned on save;
   - the style removed in the same post refused;
   - the style replaced in the same post copied with its new look;
   - a viewer sees no planning fields;
   - a plan-only post:
     - records **no** earlier look;
     - moves `updated_at`;
     - leaves the first-steps card's look step as it was.

## Task 4 — the editor's notice (Ruling 837)

**Files:** `theming/admin.py` (or the change form template the editor uses),
`theming/plans.py`, `tests/test_look_for_a_season.py`.

1. **`next_free_day(plans, plan)`:** the day after `plan.ends_on`, moved on past every
   later plan that starts on that day. Adjacent plans run on.
2. **The notice.** While a plan runs, add a `<p class="help appearance-plan-notice">`
   inside the editor's fields block, before the presets. Use the template's existing
   blocks; add **no fieldset** (nine are pinned). Its text is "Until %(date)s the site,
   with its icons and pictures, shows the style “%(name)s”. Changes to the look apply
   from %(next)s, everything else at once."
   - `date` and `next` are in `DATE_FORMAT`;
   - `name` is escaped.
3. **Tests:**
   - the notice is shown during a plan, in English and in German (with the German
     filled in by the main session, the German test is added then; here test English
     only);
   - no notice without a running plan;
   - `next` skips an adjacent plan.

## Task 5 — README, tour, what was built

- **README:** one short paragraph under the appearance section: plan a saved style for a
  stretch of days, and the site goes back by itself.
- **`docs/test-tour.md`:** one step. Save a style, plan it for today and tomorrow, open
  the home page, then remove the plan.
- **The spec:** add a short «What was built» list at the end, with anything you decided
  differently and why, numbered from Ruling 842 on.

## Notes for the implementer

- The German is the main session's job after landing. Write English msgids exactly as
  in §3 and Ruling 838, without German.
- `copy.copy` of a model instance is shallow. That is enough here: the `LOOK` fields are
  strings.
- Deferred fields (`BLOB_FIELDS`) stay deferred on the copy. No new query, as long as
  nothing reads them.
- Keep caps:
  - `site.css` ≤ 20200 bytes;
  - `appearance-admin.js` unchanged.
- Each commit message ends with exactly:

  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
  ```
