# Plan: a cover in the club's colours (round 62)

**Spec.** `docs/superpowers/specs/2026-12-16-a-cover-in-the-clubs-colours-design.md`, Rulings
1801–1833. Record your own decisions as Ruling 1850a, 1850b, … in a new §4 «What was built».

**Workflow.** Work in your worktree only. Write a test, see it fail, then make it pass. Run the
touched test files as you go, and the whole suite once at the end:

```
DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider
```

The suite takes about 10 minutes. Run it in the background into a file, and do not edit files
while it runs.

**What you must not do.**
- Never run makemessages or compilemessages, and never stage anything under `locale/`.
- Never put user-facing strings in f-strings.
- Stage only your own files, by explicit path. Never use `git add -A`, `git add .` or
  `git commit -a`.

**Commit messages.** End every commit message with exactly these two lines:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
```

## Task 1: storage, form, theme

1. `theming/models.py`:
   - Add `Appearance.CoverTint` with three values: NONE "none" «As taken», SOFT "soft» «Soft
     tint», DUO "duo" «Club colours».
   - Add the field `cover_tint` beside `cover_style`. Its verbose name is «Colours of the
     picture», and its help is the text of Ruling 1801.
   - Write one migration, numbered after the latest one on the branch.
2. `theming/forms.py`: add the field after `cover_style`, saved exactly as `cover_style` is
   (`_cover_tint_before`; empty means unchanged).
3. `theming/theme.py`:
   - Add `Cover.tint = "none"` and `cover_tint_of()`.
   - Pass the tint where `cover_style_of` is passed.
4. `theming/admin.py`:
   - Add `cover_tint` to the cover fieldset list and to `_CHOICES`.
   - Add it to the preview's `Appearance(...)`, the `text` dict and the placeholder `Cover`
     (Ruling 1807).
5. Tests:
   - field, default and migration;
   - unknown value → none;
   - the form keeps the tint on an empty post;
   - removing or replacing the cover keeps it;
   - it is not in `LOOK`, codes or saved styles.

## Task 2: the page

1. `home.html`: make the two class appends and add the link (Ruling 1812).
2. Write `signups/static/signups/tint.css` (Rulings 1804, 1805). Keep it at most 1,000 bytes.
3. Tests:
   - with «As taken», the home page is byte for byte as before, in all three styles and with
     a notice;
   - the classes and the link appear only for soft or duo;
   - tint.css is within its cap, guarded, and has the dark selectors;
   - no other page links it;
   - update the literal `<div class="cover cover-beside">` test.
4. Check it in Chromium on your own port 8612:
   - every style with every tint, at 390 and 1280, light, dark and `data-mode` dark;
   - forced colours, emulated with `page.emulateMedia({ forcedColors: 'active' })`.

   Screenshot each case and look at the screenshots. Sample pixel colours to show:
   - the duotone's darkest and lightest areas sit near the deep and pale colours;
   - the soft tint leans towards the accent;
   - forced colours shows the photo as taken.

   Record the numbers as rulings.

## Task 3: the editor's script

1. In appearance-admin.js, turn `cover_style`'s handling into one list of cover fields
   (Ruling 1807, builder check 1827).
2. Raise the cap to 16,800 in every test that pins 16,700.
3. Re-pin the length and hash where they are pinned, citing the new ruling.
4. Prove in Chromium that choosing a tint reloads both home previews with `cover_tint`, and
   that the email preview does not receive it.

## Task 4: wrap up

1. Add one short README paragraph under the cover picture part.
2. Run the whole suite once.
3. Write §4 of the spec.
4. Commit.
5. Report back:
   - the hashes;
   - every new English string, exactly;
   - tint.css's size and the script's size;
   - the browser numbers.
