# Plan: round 30, larger text

Spec: `docs/superpowers/specs/2026-12-16-larger-text-design.md` (Rulings 337–344; §8
binds). Start from the working branch after round 29 is merged. Tests first. Commit
after each task. Full suite at the end. Do not touch `locale/`.

1. **Model.** `TextSize` choices, `Appearance.text_size`, `EarlierLook.text_size`,
   migration `theming/0012_text_size`, `LOOK` order (§8.7). Update the pinned tests.
2. **Theme.** `Theme.text_size`; the rule in `Theme.css` and in `css_for_mode(text=True)`;
   the callers (§8.1). Tests: byte-identical for Standard; the rule once, before the
   first `@media`; the dark-off page; programme and poster unaffected.
3. **Stepper buttons** in `rem` (§8.3), with a test.
4. **Editor.** `_CHOICES`, `_DIFFERENCES` labels, the `looks` array, the earlier-look
   buttons' attribute, the form helpers in tests. Tests as in spec §4.
5. **README** (§8.11).
6. **Browser check:** with Larger text, the computed root size is 18px; `scrollWidth`
   equals the viewport at 320, 390 and 1280 px on the home page (list and cards), a
   session page with the form, the sent page and the manage page; the preview follows
   the select; an earlier look restores it. Screenshots at 390 px, Standard and Larger
   side by side. Report msgids, results and screenshot paths.
