# Plan: round 34, your own styles

Spec: `docs/superpowers/specs/2026-12-16-own-styles-design.md` (Rulings 388–407; §6 binds).
Start from the working branch after round 32 (reach the club) is merged. Tests first.
Commit after each task. Full suite at the end. Do not touch `locale/`.

1. **Model.** `theming.SavedStyle` (Rulings 388, 402, 405): `name`, `name_key`
   (`max_length=120`, unique), the eleven look fields as on `EarlierLook` (no choices),
   `saved_at` (`auto_now_add`); ordering `["saved_at", "id"]`; `save()` normalises the
   look through a helper shared with `EarlierLook.save()` and sets `name_key`. Migration
   `0015_savedstyle` after round 32's leaf. Tests: key, collapsing, uniqueness, ordering
   with equal times, normalisation, migration dependency, `makemigrations --check`.
2. **Form.** `save_style_as` and `remove_styles` declared on `AppearanceForm`; cleaning,
   limit and tick-and-retype (Rulings 389, 390, 398, 399, 403); one method that applies
   removals and the save to a saved `Appearance`. Tests per §4 and §6 at the form level.
3. **Admin.** `get_fieldsets` (Ruling 401); `save_model` calls the form method after the
   save and adds the messages (Ruling 406); `render_change_form` passes `saved_styles`.
   Tests: fieldset place with and without styles, view-only page, messages, no earlier
   look for a name-only save, first steps unchanged.
4. **Row.** The template row and the two CSS rules (Rulings 392, 400, 407). Tests: hidden
   without styles and for view-only users, order, attributes, split swatch, escaping, the
   script byte-identical.
5. **Earlier looks.** Named after a style (Ruling 404). Tests per §6.
6. **README.** A bullet under **Your club's look**.
7. **Browser check** (Chromium via `require('playwright')`): save two styles, reload,
   click each and see the form and both previews follow; replace one; remove one; the
   seventh refused with the message on the field; a 40-character name at 390 px wraps;
   axe-core on the editor with styles. Report msgids, results and screenshot paths.
