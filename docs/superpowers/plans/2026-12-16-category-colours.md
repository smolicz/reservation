# Plan: round 35, a colour for each category

Spec: `docs/superpowers/specs/2026-12-16-category-colours-design.md` (Rulings 408–437;
§6 binds). Start from the working branch after round 34 is merged. Tests first. Commit
after each task. Full suite at the end. Do not touch `locale/`.

1. **Model.** `COLOUR_CHOICES`, `COLOUR_HEX`, `Category.colour`, `Category.colour_hex`;
   migration `signups/0012_category_colour` (Rulings 408, 409, 431, 434). Tests: choices
   in order, default, unknown key gives "", migration place, `makemigrations --check`.
2. **The dot.** The `category_dot` tag; the chips and the labels (Rulings 410, 411, 412,
   430, 431). Tests: one dot per place with the table's colour, `aria-hidden`, first in
   its span; no colour gives the old markup byte-for-byte (chips, list rows, cards,
   session page); unknown key gives no dot; «Toddlers · ● Whole family» order; the «+N»
   label has none; the home page's query count unchanged.
3. **CSS.** The rules of Rulings 430 and 432 in `site.css`, the cap per Ruling 437. Tests:
   the rules exist, the forced-colours block comes after the chip's, the round-24 CSS
   tests still pass.
4. **Admin.** Rulings 433: the field and radio buttons with dots, the list column, the
   session boxes, the admin rule. Tests: change form markup, list column, boxes with and
   without colour, saving a colour.
5. **Examples.** Ruling 435. Tests: the three colours; a club's own category of the same
   name keeps its colour; Remove examples unchanged.
6. **README.** A sentence where the categories are described.
7. **Browser check** (Chromium via `require('playwright')`): the home page (list and
   cards), a chosen chip, the session page, light and dark, forced colours, 320 px and
   1280 px, a 40-character name; no sideways scroll; axe-core; the admin change form and
   session boxes. Report msgids, results and screenshot paths.
