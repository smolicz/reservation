# Plan: round 28, a font for headings

Spec: `docs/superpowers/specs/2026-12-16-heading-font-design.md` (Rulings 311–322; §8
binds). Start from the working branch after round 27 (a second colour) is merged. Tests
first. Commit after each task. Full suite at the end. Do not touch `locale/`.

1. **Model.** `heading_font` on `Appearance` and `EarlierLook`, migration
   `theming/0011_heading_font`, the `normalise_heading` helper and its six call sites
   (§8.8). Tests: default, normalising on save and on recording, the lossy case.
2. **Theme and pages.** `Theme.heading_font`, `heading_stack`, `heading_font_preload`;
   `--heading-font` from `_shape()`; extra faces; the second preload link in three
   templates; the `site.css` rule (§8.3) and the programme and poster rules (§8.6); caps.
   Tests: byte-identical CSS for `same`, the base block only, faces and preload order,
   Standard headings preload nothing, the poster's long title still fits one page.
3. **Emails.** Snapshot an email first; then the conditional inline styles (§8.7). Tests:
   byte-identical with `same`; Literata's mail stack on the club name and title with
   Classic headings.
4. **Pictures.** Share picture, link card and icons (§8.5). Tests: the stems each text
   uses (extend the existing spies), bytes differ after saving Classic headings, and a
   title in a script Literata lacks is judged with the heading stem.
5. **Editor.** `LOOK`, `_CHOICES`, the `looks` array, the two kinds of buttons, earlier-look
   labels and `_preset_named` (§8.9–8.10), first steps (§8.11), the `form_data` helpers.
   Tests as in spec §4.
6. **README** (§8.13).
7. **Browser check** (Chromium via `require('playwright')`): Classic headings over Modern
   text on the home page (list and cards), a session page, the programme and the poster,
   at 390 px and 1280 px, light and dark; the preview follows the select; a ready-made
   style resets it; an earlier look restores it; the share picture and the home-screen
   icon with Classic headings. Report msgids, results and screenshot paths.
