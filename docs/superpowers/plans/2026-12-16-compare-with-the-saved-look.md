# Plan: compare with the saved look (round 68)

Spec: `docs/superpowers/specs/2026-12-16-compare-with-the-saved-look-design.md` (Rulings
2401–2410, builder check 2421–2426; where they differ, 2421–2426 win). Implementer's own
rulings 2450a….

Test first; commit per task, staging files by explicit path.

## Task 1 — the markup and the CSS (2401, 2402, 2405, 2406, 2410, 2424)

- `change_form.html`, inside `.appearance-previews`: after the page switch's `div`, the
  button `<button type="button" class="appearance-compare" aria-pressed="false" hidden>`
  «Show the saved look»; before the dark-mode note, `<p class="appearance-compare-said"
  hidden>` «The previews show the saved look. Press again to see your changes.» Both only
  with `has_change_permission`; translator comments.
- CSS in the editor's `<style>` block: the button shares the page switch buttons' rules
  (normal, pressed, focus ring); `[hidden]{display:none}` for both new elements.
- Tests: present for an organiser who may change (English words), absent for a viewer; order
  in the page (switch < button < line < dark note < row); the switch's `div` still holds
  exactly its two buttons; three iframes still.

## Task 2 — the script tag (2407, 2424)

- `extrahead`: `compare.js` with `defer` after the other editor scripts, only with
  `has_change_permission`. Tests: one tag, after `appearance-admin.js`'s (and `pick.js`'s),
  none for a viewer; the existing script-order tests stay green.

## Task 3 — compare.js (2403, 2404, 2421, 2422, 2426)

- `theming/static/theming/compare.js`, ≤ 1500 bytes, no words: baseline of each
  `iframe[data-preview-url]`'s `src`; a `Map` of own writes; one `MutationObserver`
  (`attributeFilter: ["src"]`, `subtree: true`) on the previews' row: a foreign write unhides
  the button if its value differs from the baseline, and if pressed, unpresses (button
  `aria-pressed="false"`, line hidden) without touching the frames. Press: remember each
  frame's `src`, then load `previewUrl` + `mode` (+ `page` from the switch's pressed button,
  not for `data-fit-height`); show the line. Unpress: put each remembered `src` back; hide
  the line.
- Static tests: size; no words; `MutationObserver`, `attributeFilter`, `aria-pressed`; never
  `submit`, never `requestSubmit`; `data-fit-height` guard; `new URL(`.

## Task 4 — the preview view (2403, 2423)

- A test: the preview view with only `mode=light&page=home` renders the saved accent's
  colours and the saved club name, while the same with `accent=…` renders the changed one.
  README: a short paragraph, with the known limit about an unsaved cover.

## Task 5 — browser check (implementer, own server on port 8654)

Logged in as an organiser on a copy of a demo database: change the club colour, see the
button appear; press: the three previews show the saved colour, the line shows; press again:
the changed colour, the line hidden; press, then type in the club name: unpressed, the new
name; press, then the page switch: unpressed, the session page with the changes; press, then
«Try a new look»: unpressed; keyboard only (Tab to it, Space, Enter); axe on the editor at
1280 and 390 px; German. Screenshots in the scratchpad. Stop the server by its PID.

## Task 6 — full suite in the worktree, then report

`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
