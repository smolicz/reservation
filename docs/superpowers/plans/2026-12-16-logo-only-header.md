# Plan: round 31, a header with the logo alone

Spec: `docs/superpowers/specs/2026-12-16-logo-only-header-design.md` (Rulings 351–359;
§7 binds). Start from the working branch after round 30 (larger text) is merged. Tests
first. Commit after each task. Full suite at the end. Do not touch `locale/`.

1. **Model and theme.** `Appearance.logo_alone` after `club_name`, migration
   `theming/0013_logo_alone` after `0012_text_size`; `Theme.logo_alone` from
   `theme_from`. Tests: default, migration order, `makemigrations --check`, the theme
   carries it.
2. **Form and fieldsets.** `Meta.fields` (after the look fields), `get_fieldsets` (after
   the logo's fields, before the club name), label and help as in spec §2. Tests: place
   for an editor with and without a logo, the view-only page, label and help.
3. **Header and CSS.** The template branch and the `.brand-alone` rule (§7.1, §7.3).
   Tests: logo and tick give the image alone with the name in use as `alt` (also with a
   blank club name), `height="56"` and the class; no tick, or no logo, gives the old
   markup byte-for-byte; the 404 page follows; the CSS rule exists; `site.css` stays
   under its cap.
4. **Not a look.** Tests: not in `LOOK`; changing only the tick records no earlier look;
   first steps ignore the tick set through the model (Ruling 359).
5. **Previews.** `preview_appearance` reads `logo_alone` when present; the first preview
   addresses carry the saved value; the script sends `1` or `0` and listens for
   `change`. Tests: the preview view with `logo_alone=1` and `=0` and without it; string
   pins on the script; the script's size cap (raise to 16384 only if needed, §7.6).
6. **README.** A bullet next to the logo and header bullets in **Your club's look**.
7. **Browser check** (Chromium via `require('playwright')`): a square crest and a wide
   wordmark (draw both with Pillow), with and without the tick, at 390 px and 1280 px,
   light and dark, light and coloured header, with a header pattern; no sideways scroll;
   the previews follow the tick at once; axe-core on the home page with the tick (the
   link's name is the club name). Report msgids, results and screenshot paths.
