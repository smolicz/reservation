# Design Studio Implementation Plan

**Goal:** A club can put its colour in the header band. The theme editor previews the home page as well as the session page, following unsaved edits (club name, welcome text, cover focus, the remove tick, a newly chosen cover file). It offers colours from the cover picture.

**Architecture:**
- **Header style.** A new look field `Appearance.header` (`light`/`colour`). The palettes gain `header` and `on_header`; the theme emits them as CSS variables; `base.html` adds one class for the coloured band.
- **Preview.** `preview_view` takes `page`, `club_name`, `welcome_text`, `cover_focus` and `cover`. The home page preview uses the same query as the home view (`upcoming_sessions`). A new cover file never leaves the browser: the preview renders a transparent placeholder that the editor script fills.
- **Cover colours.** The logo colour extraction becomes a shared `mainColours`, run on the saved cover's small file or a chosen file.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS, the existing editor script (modern JS, already in use).

**Spec:** `docs/superpowers/specs/2026-12-16-design-studio-design.md`. Section 8 ("Builder check amendments") is binding and wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.**
  - Run them from the repo root (or your worktree's root) as `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest -q -p no:cacheprovider`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Where you work.** Each task runs in its own git worktree on its own branch, which the controller creates and names in your prompt. Work, test and commit only there, and never push. Task 4 is done by the controller.
- **TDD.** Write each test first and watch it fail for the right reason before writing the code. Paste the failing and passing output in your report.
- **Budgets (Ruling 48).** `signups/static/signups/site.css` at most 14690 bytes; `theming/static/theming/appearance-admin.js` under 8192 bytes. No new JavaScript or CSS files.
- **Contrast.** Text at least 4.5:1, controls and focus outlines at least 3:1, in light and dark mode.
- **Escaping.** Free text (club name, welcome text) is always escaped. No `mark_safe` on anything containing free text.
- **Translations.** All user-facing text goes through Django translation. Do not edit `locale/`; Task 4 translates.
- **Test language.**
  - `LANGUAGE_CODE` defaults to `"de"`.
  - Tests that assert English text set `settings.LANGUAGE_CODE = "en"`, and requests send `HTTP_ACCEPT_LANGUAGE="en"` (admin tests use the `EN` dict from `tests/test_admin.py`).
- **Existing tests.** Keep them and the text they assert on. Change one only where the spec changes the behaviour it checks; the tests expected to change are listed in each task. Say in your report which you changed and why.
- **Staging.** Stage only your own files, by explicit path, and commit with `git commit -F <msgfile> -- <your paths>`. Never `git add -A`, `git add .` or `git commit -a`.
- **Commits.**
  - The subject starts with `feat:`, `fix:` or `docs:`.
  - The message ends with exactly these two lines:
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
    `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. Contrast: the header text has at least 4.5:1 on its band in both modes for every club colour, and the dark band stands out from the page (at least 1.2:1).
2. A club that changes nothing sees no change: the light header looks exactly like today, and `theme_color_dark` is unchanged for it.
3. The preview never loads picture bytes, never shows anything that is not public, escapes free text, and falls back safely on bad parameters.
4. A new cover file never leaves the browser before Save.
5. The editor works without JavaScript.

---

### Task 1: The header style

**Files:**
- `theming/models.py`, `theming/migrations/0003_*.py` (generated with `makemigrations`; `makemigrations --check` clean afterwards);
- `theming/palette.py`, `theming/theme.py`, `theming/presets.py`, `theming/forms.py`, `theming/admin.py` (`LOOK`, `_CHOICES` only);
- `theming/templates/admin/theming/appearance/change_form.html` (`data-header` on preset buttons), `theming/static/theming/appearance-admin.js` (`names` gains `"header"` only);
- `signups/templates/signups/base.html`, `signups/static/signups/site.css`;
- tests: new `tests/test_header_style.py`; `tests/test_member_pictures.py` `test_css_rules` cap (14090 + 600, comment "round 7: the header style may add 600 bytes").

- [ ] **Model** (spec §5.1, Ruling 36): `Appearance.Header` with `LIGHT = "light", _("Light")` and `COLOUR = "colour", _("Club colour")`; `header = models.CharField(_("Header"), max_length=10, choices=Header, default=Header.LIGHT, help_text=_("The band at the top of every page."))`. Migration 0003.
- [ ] **Palette** (Ruling 37 as amended by §8.1, §8.10): `Palette` gains `header: str` and `on_header: str` before `adjusted`. `build_palettes(accent, tinted=False, coloured_header=False)`. Light: light header → `header=card`, `on_header=text`; colour → `header=accent` (the button colour), `on_header=on_accent`. Dark: light header → `header=card`, `on_header=text`; colour → `band = step_until(mix(accent, bg, 0.3), WHITE, [bg], 1.2)` (`accent` here is the club colour as given, `bg` the dark page background), `on_header = step_until(DARK_TEXT, WHITE, [band])`.
- [ ] **Theme** (§5.1, Ruling 40): `_colours` emits `--header:` and `--on-header:`; `Theme.header: str = "light"`; `theme_from` passes `coloured_header` and `header`; `theme_color_dark` returns `self.dark.header`.
- [ ] **Presets** (Ruling 39): Lake, Berry, Slate get `"header": "colour"`; Forest, Sunshine, Coral `"header": "light"`. The change form's preset buttons get `data-header="{{ preset.header }}"`. The script's `names` gains `"header"` (nothing else in the script changes in this task).
- [ ] **Form and admin** (§8.10): `AppearanceForm.Meta.fields` gains `"header"` (after `"corners"`); `LOOK` and `_CHOICES` gain `header` so the preview takes it.
- [ ] **Member pages** (§5.2, Rulings 38, §8.11, §8.13): `base.html` header class `site-header-colour` for the colour header. `site.css`: `.site-header` background `var(--header)`; `.brand` colour `var(--on-header)`; `.site-header-colour { border-top: 0 }` (bottom border stays); `.site-header-colour .brand img { background: #fff; padding: 4px; border-radius: min(var(--radius), 8px) }`; a focus outline on `.site-header-colour .brand:focus-visible` in `var(--on-header)`; print resets `--header: #fff; --on-header: #000`. Update the variables comment at the top of `site.css`.
- [ ] **Tests** (`tests/test_header_style.py`):
  - the Ruling 37 sweep: all presets, `#000000`, `#ffffff`, `#ffff00`, `#0000ff`, `#808080`, and every colour of a 9-step RGB grid, plain and tinted: light `contrast(on_header, header) >= 4.5`; dark the same and `contrast(header, bg) >= 1.2`;
  - light header colours equal the card and text colours in both modes;
  - `Theme.css` contains `--header:` and `--on-header:` in the light and dark blocks; `css_for_mode` too;
  - `theme_color_dark` equals the dark card colour for the light header and the dark band for the colour header;
  - member pages (home, a session page, signup_sent, confirm_result, manage, privacy) carry `site-header-colour` only with the colour header;
  - the editor shows the Header field, saves `colour`, and a view-only organiser sees it read-only;
  - each preset button carries the right `data-header`;
  - the preview (`?header=colour`) renders the coloured header; a bad value keeps the saved one.
- [ ] Full suite, commit `feat: a header band in the club colour`.

### Task 2: The home page preview and live edits

**Files:**
- `signups/views.py` (`upcoming_sessions`), `theming/admin.py` (`preview_appearance`, `preview_context`, `preview_view`, `render_change_form`);
- `theming/templates/admin/theming/appearance/change_form.html` (page switch), `theming/static/theming/appearance-admin.js`;
- `entrypoint.sh` (`--limit-request-line 8190`);
- tests: new `tests/test_preview_home.py`; `tests/test_appearance_admin.py` `test_preview_shows_dark_mode…` and `tests/test_design.py` `test_preview_sets_the_mode_for_fixed_colours` add `page=session` (§8.9); `tests/test_theming.py` script cap renamed to `test_appearance_script_stays_under_eight_kilobytes`, `< 8192`, comment "Ruling 48".

- [ ] **Shared query** (§8.5): `upcoming_sessions(now, limit=None)` returns the home list; the home view uses it; behaviour and query count unchanged.
- [ ] **Preview parameters** (Rulings 42–45, §8.4, §8.6):
  - `page`: `home` (default, also for unknown values) or `session`;
  - `club_name` (cut to 100) and `welcome_text` (cut to 1000): used when present, even empty;
  - `cover_focus`: one of the focus values, else the saved one;
  - `cover`: `none` → no cover; `new` → the placeholder cover of §8.6 at the chosen focus; anything else → the saved cover.
  - `preview_appearance` copies the saved cover facts (`cover_width`, `cover_height`, `cover_small_width`, `cover_small_height`, `cover_focus`), never bytes.
  - Both preview contexts pass `"club_name": theme.club_name`. The home preview context is `{"sessions": upcoming_sessions(now, limit=3), "theme": …, "theme_css": …, "preview_mode": mode, "club_name": …}`.
- [ ] **Editor** (§3, §8.7, Ruling 47): `render_change_form` adds `page=home`, `club_name` and `welcome_text` to the light and dark preview URLs, and `club_name` to the email preview URL. The page switch: `<div class="appearance-page-switch" role="group" aria-labelledby="…" hidden>` with a label "Show" and two `<button type="button" aria-pressed>` "Home page" (pressed) and "Session page"; styled like the preset buttons, the pressed one marked by more than colour (e.g. a 2 px border and bold).
- [ ] **Script:**
  - the switch: shown by the script; pressing a button updates `aria-pressed` and reloads the light and dark previews with that page;
  - `club_name` and `welcome_text` reload on `input` (300 ms debounce, like the colour);
  - `cover_focus` (change), `remove_cover` (change) and `cover_upload` (change) reload; with a chosen file, `cover=new` and, on each light/dark frame's `load`, `.cover img`'s `src` set to the file's object URL (one URL per chosen file, revoked when the file changes); else with the tick, `cover=none`;
  - Ruling 49: leave `welcome_text` out of a URL that would be over 8000 characters;
  - the email preview gets `club_name` but no page or cover parameters.
- [ ] **Tests** (`tests/test_preview_home.py`): default page is home with real upcoming sessions (at most three, the list in one query — use `django_assert_max_num_queries` around the view and compare with the session page's count, or count queries naming the session table); the empty notice with none; unknown `page` → home; `page=session` shows the sample session; live `club_name` reaches the header, `<title>` and footer; `welcome_text` live and escaped (`<script>` arrives as `&lt;script&gt;`); empty `welcome_text` param hides the saved text; `cover_focus=bottom` moves the crop; `cover=none` hides the band; `cover=new` renders the placeholder GIF and no `srcset`; the appearance used has the blob fields deferred or absent (no `cover_large`/`cover_small`/`logo` loaded); `render_change_form` URLs carry `page=home` and the club name; the switch markup is `hidden` and has two `type="button"` buttons with `aria-pressed`; the view-only organiser still gets previews; `entrypoint.sh` contains `--limit-request-line 8190`.
- [ ] Full suite, commit `feat: the theme editor previews the home page and follows unsaved edits`.

### Task 3: Colours from the cover picture

**Files:** `theming/static/theming/appearance-admin.js`, `theming/templates/admin/theming/appearance/change_form.html`, `theming/admin.py` (`render_change_form` only), tests in `tests/test_theming.py` (or a new `tests/test_cover_colours.py`); the script cap test becomes `test_appearance_script_stays_under_ten_kilobytes`, `< 10240` (Ruling 56, spec §8.15).

- [ ] **Script** (§5.4, Ruling 46): `logoColours` becomes `mainColours` (same algorithm; keep the smoothing-off line and comments the existing tests look for). Two swatch rows, logo first, cover second, built by one shared function (no copy of the logo row code), each with its own token and its own label; a row with no colours is removed. The cover row reads the saved cover's small URL (`data-cover-url`) or the chosen `cover_upload` file. Choosing a cover swatch sets the club colour, syncs the picker and reloads the previews, like the logo swatches.
- [ ] **Template:** the script tag gains `data-cover-url="{{ cover_small_url }}"` (only when there is a cover; `render_change_form` passes `cover_small_url` from `theme_from(obj).cover.small_url`) and `data-cover-swatches-label="{% translate 'From your cover picture:' %}"`.
- [ ] **Tests:** the script tag carries `data-cover-url` with a cover and not without; the label attribute; the script defines `mainColours` and no longer `logoColours`; existing logo-colour tests still pass (update their function name only if they assert it).
- [ ] Full suite, commit `feat: colour suggestions from the cover picture`.

### Task 4: German, README, docs (controller)

- [ ] `makemessages`, translate the new msgids (spec §5.5, §8.12), `msgcat --width=79`, `compilemessages`, no fuzzy, no "ß".
- [ ] README "Your club's look": the header choice, the home preview and cover colours.
- [ ] `tests/test_german_round7.py`: the editor's Header field, its choices and help text, the page switch and the cover swatch label render in German; RED on the old `.mo`.
- [ ] Full suite, commit `feat: German for the design studio; docs`.
