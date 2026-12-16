# Plan: round 36, the Appearance editor in sections

Spec: `docs/superpowers/specs/2026-12-16-editor-sections-design.md` (Rulings 420–453;
§6 binds). Start from the working branch after round 34 is merged. Tests first. Commit
after each task. Full suite at the end. Do not touch `locale/`.

1. **Sections.** `get_fieldsets` builds the eight sections in both branches (Rulings 420,
   423, 425, 448, 450, 451). Tests: the names and fields per state (editor with and
   without logo, cover and styles; viewer with and without logo and cover), every form
   field exactly once, no form-only name for a viewer; update the pinning tests listed in
   §6 in the same commit, each to the new order.
2. **Previews beside the form.** The template's wrapper and the CSS of Ruling 445; the
   link of Ruling 446. Tests: the wrapper holds the fieldsets then the previews; the
   previews are no longer in `after_field_sets`; the media query and sticky rule exist;
   the link points at the heading; the script is byte-identical.
3. **README.** One sentence: the page is in sections and, on a wide screen, the previews
   sit beside it.
4. **Browser check** (Chromium via `require('playwright')`): at 1440 px the previews are
   beside the fields and stay in view while scrolling through all sections; changing the
   club colour updates them in view; at 1280 and 390 px they are below and the link
   jumps to them; nothing scrolls sideways; the logo and second-colour suggestions still
   appear; ready-made and own styles still apply; axe-core on the editor at 1440 and 390
   px; a viewer's page. Report msgids, results and screenshot paths.
