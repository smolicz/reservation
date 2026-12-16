# Round 25: picture cards on the home page — plan

Spec: docs/superpowers/specs/2026-12-16-picture-cards-design.md (Rulings
239–245; §8 is binding over earlier sections).

Global constraints:
- Start from the working branch after round 24 (categories) is merged.
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"`.
- `site.css` is not touched (§8.6).
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — the choice (§8.1, §8.2, §8.7)

Model, migration, `LOOK`, theme, form, admin `_CHOICES`/`_DIFFERENCES`, the
JS and the earlier-look button; the existing tests in §8.7. Commit.

## Task 2 — the cards (§8.3–§8.6, §8.8, §8.9)

`upcoming_sessions`, `home.html`, new `cards.css`, the new tests. Design
with care: generous but calm; the picture is the hero of each card, the
text block stays the same as in the list; the panel for sessions without a
picture should look intentional, not empty.

Then look at it in Chrome (Playwright; `require('playwright')` works,
`chromium.launch()` needs no options): the demo home page in cards layout at
375, 900 and 1440 px, light and dark, both header styles, with and without
pattern, with a session without picture, with a portrait and a very wide
picture, and the Appearance page's preview switching layouts. axe
(`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`)
on the cards home page. Check the view transition from a card to its
session page still moves the picture and the date. Fix what looks wrong.

## Report

Commits, tests, screenshot paths (best five), axe results, every new msgid
with context, the migration name, the full-suite result.
