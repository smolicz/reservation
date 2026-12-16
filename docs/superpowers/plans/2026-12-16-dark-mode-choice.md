# Dark Mode Choice Implementation Plan

**Goal:** A club chooses whether its public pages follow the device's dark mode or are always light, and sees the effect in the theme editor's previews.

**Architecture:**
- **The setting.** A new `Appearance.dark_mode` field (`auto`/`off`) reaches `Theme.dark_mode` (bool).
- **Public pages.** With `off`, `base.html` marks the page `data-mode="light"`, gets the light theme CSS only, and has one `theme-color`.
- **The editor.** The editor gets the select, a preview clamp and a note under the dark preview.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS and JS.

**Spec:** `docs/superpowers/specs/2026-12-16-dark-mode-choice-design.md`. Section 8 ("Builder check amendments") is binding and wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.** `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` from your worktree's root. The full suite (about 115 s) must pass before every commit.
- **Where you work.** Your own git worktree and branch, named in your prompt. Never push. Task 3 is the controller's.
- **TDD.** Tests first; watch them fail for the right reason; paste RED and GREEN in your report.
- **Byte-identical for `auto`.** Pages for a club that keeps `auto` stay byte-identical to today; prove it with a test comparing the home page HTML against the rendering without the change (for example, assert the exact `<html …>` line and the two metas).
- **Budgets.** `site.css` at most 14990 bytes. `appearance-admin.js` at most 10240 bytes.
- **Contrast.** Text at least 4.5:1, controls at least 3:1. Nothing new is coloured in this round.
- **Translations.** All user-facing text through Django translation. Do not edit `locale/`.
- **Test language.** `LANGUAGE_CODE` defaults to `"de"`; English assertions set `settings.LANGUAGE_CODE = "en"` and send `HTTP_ACCEPT_LANGUAGE="en"`.
- **Existing tests.** Keep them; change one only where §8 says so (`form_data()` gains `dark_mode`; tests/test_cover_home.py's literal dimming rule). Report every change.
- **Staging and commits.** Stage only your own files by explicit path; `git commit -F <msgfile> -- <paths>`; never `git add -A`, `git add .` or `git commit -a`. Messages end with exactly:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. `off` gives a fully light page on a dark-mode device: no dark rule left, form controls light, one `theme-color`.
2. `auto` is byte-identical to today.
3. Presets never change the choice; the preview shows what a dark-mode device gets.
4. The note's accessibility, and no regression for view-only organisers.

---

### Task 1: The setting and the public pages

**Files:** `theming/models.py` + migration `theming/migrations/0004_dark_mode.py`, `theming/theme.py`, `theming/context.py`, `theming/forms.py` (Meta.fields), `signups/templates/signups/base.html`, `signups/static/signups/site.css`; tests: new `tests/test_dark_mode_choice.py`, `tests/test_appearance_admin.py` (`form_data()` only), `tests/test_cover_home.py` (the dimming literal only).

- [ ] **Model** (Ruling 78, §8.5): nested `DarkMode` (`AUTO = "auto", _("Follow the device")`, `OFF = "off", _("Always light")`); `dark_mode = models.CharField(_("Dark mode"), max_length=4, choices=DarkMode.choices, default=DarkMode.AUTO, help_text=_("Phones and computers set to dark mode get a dark version of the pages. Choose “Always light” if your logo or cover picture does not suit a dark page."))`; migration.
- [ ] **Theme**: `Theme.dark_mode: bool = True`; `theme_from` per §8.5. **Context**: `theme_css` per spec §4. **Form**: §8.2.
- [ ] **base.html** per §8.7. **CSS** per §8.8.
- [ ] **Tests:**
  - With `off`, for home, a session page, privacy, the manage page and the sent page:
    - `<html lang="de" data-mode="light">`;
    - the inline theme CSS has no `prefers-color-scheme` and has `color-scheme:light`;
    - exactly one `theme-color` meta, without `media`, with the light accent.
  - With `auto`, the exact `<html lang="de">` line and both metas as today.
  - The admin saves `off` and the home page follows within the same process; the cache is cleared on save.
  - A bad stored value follows the device.
  - The CSS dimming rules per §8.8, with no unscoped `.cover img` filter inside the dark media query.
  - The budget.
- [ ] Full suite, commit `feat: a club can keep its pages always light`.

### Task 2: The editor

**Files:** `theming/admin.py` (`LOOK`, `_CHOICES`, the preview clamp, `render_change_form` `dark_off`), `theming/templates/admin/theming/appearance/change_form.html` (the note), `theming/static/theming/appearance-admin.js` (`looks`, the note toggle); tests: new `tests/test_dark_mode_editor.py`.

- [ ] **Admin** per §8.4, §8.5, §8.9. **Template** per §8.9. **Script** per §8.1 and §8.9.
- [ ] **Tests:**
  - The select comes right after Header, with the help text.
  - A view-only organiser has no `name="dark_mode"`.
  - The note sits under the dark preview only: hidden for a saved `auto`, shown for `off`, inside an always-present `aria-live="polite"` region.
  - The preview with `dark_mode=off&mode=dark` renders `data-mode="light"` and the light accent, for `page=home` and for `page=session`.
  - `dark_mode=bogus` keeps the saved value.
  - The initial preview URLs carry `dark_mode`.
  - The script: `looks` includes `dark_mode`, the preset loop iterates `names`, and it stays under budget.
- [ ] Full suite, commit `feat: the dark mode choice in the theme editor`.

### Task 3: German, README, browser check (controller)

- [ ] `makemessages`, translate (§8.3), `msgcat --width=79`, `compilemessages`; no fuzzy, no "ß"; `tests/test_german_round10.py`, RED on the old `.mo`.
- [ ] README "Your club's look": a **Dark mode** bullet.
- [ ] Browser:
  - A dark-mode device on a club set to `off` shows the light page.
  - Axe is clean.
  - The editor toggles the note and the dark preview.
  - Presets keep the choice.
