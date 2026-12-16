# Round 12: fonts that look the same on every device — plan

Spec: docs/superpowers/specs/2026-12-16-fonts-everywhere-design.md (Rulings
95–102; §8 binding over earlier sections).

Global constraints: tests first (see each fail for the right reason); full
suite before committing; new text translatable, `locale/` untouched (the
controller adds German); stage only your files by explicit path and commit
with `git commit -F <msgfile> -- <paths>` ending with the brief's trailer
lines.

## Task 1 — self-hosted fonts and five choices

Files: theming/static/theming/fonts/ (8 woff2 + 4 `<stem>-OFL.txt`, copied
byte for byte from /tmp/claude-0/s/869182837240/scratchpad/fonts/
fontsource-variable-<name>-5.3.1/package/files/ and package/LICENSE),
theming/models.py, theming/migrations/0005_font_choices.py,
theming/forms.py, theming/theme.py, theming/presets.py,
signups/messages.py, signups/templates/signups/base.html,
the poster template, config/settings.py, tests (new
tests/test_fonts_everywhere.py; tests/test_email_html.py and
tests/test_appearance_admin.py as §8.5 and §8.7 say).

1. Files and licences (§4, §8.11): a test that every URL in every family's
   `font_faces` exists under theming/static, starts with `wOF2`, is under
   60 KB, and that each family has its OFL file.
2. Model choices, migration, form help text (§8.1, §8.2).
3. FONT_STACKS, FONT_FACES, Theme fields, theme_from, the `@font-face`
   text appended at the end of `css` and `css_for_mode` (§3 Ruling 97,
   §4, §8.3, §8.4, §8.10); tests per choice: family first in `--font`, two
   face rules with the right URLs, `font-display:swap`, the weight range,
   both unicode-ranges, `format("woff2")`; standard and a bogus value: no
   faces, no preload; both CSS strings still start with
   `:root{color-scheme`.
4. Preload in base.html and the poster (§8.8); tests for a page and the
   poster, and none for standard.
5. Presets: Lake → modern (§8.7).
6. Emails (§8.5) and the consistency test (§8.6).
7. Whitenoise immutable fonts (§8.9).

## Task 2 — controller

German (r12_de.py), tests/test_german_round12.py with a RED proof on the old
.mo, README (§8.13), browser check (each font on the home page and the
session page in Chromium — which has no `ui-rounded`, so "Rounded" proves
the fix — light and dark, axe; the font file requested once, preload used;
the editor preview switching fonts), final review (opus), fixes.
