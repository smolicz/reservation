# Round 94: choices you can see, and a feel in one click («Wahl, die man sieht, und eine Wirkung mit einem Klick»)

Date: 2026-12-17. Rulings 4901–4914; builder check 4921–4939 (§3); main session 4940–4959;
built 4960a… (§4).

## 1. Why

The editor's visual choices are words in dropdowns (critique 89, finding 17). Background,
font, heading font, corners, cards, buttons, pattern and edge are each a `<select>`. To learn
what «Kräftig» or «Welle» means, an organiser opens the list, picks a word and hunts for it in
the preview. Round 93 makes the preview show the part; this round makes the choice show itself.
Current theme builders draw such choices as small pictures (a rounded square, a mini button,
«Aa» in the font) instead of words. That is general practice, not a source cited for this
round.

The nine ready-made styles set colours, letters, corners and the header. They leave cards,
buttons, edge and pattern as they are (Ruling 350). Clicking «Beere» therefore never gives a
playful page, and the critique's bold rust look took five separate dropdowns to build.

The code says why the choices are selects today. Ruling 566 kept «Karten» «a select, not
radios», because the editor's scripts read every look field as an element with `.options`, a
listener and `dispatchEvent`. For a radio group, `form.elements.namedItem(name)` returns a
`RadioNodeList`. It reads and writes `.value`, but it has no `options`, no `addEventListener`
and no `dispatchEvent`. `appearance-admin.js` (its per-field listeners and the styles' value
check), `look-mix.js` (its option lists and its `put`) and `look-code.js` (its `read` and its
apply) would each break. Round 93 left all three alone. Its following reads names from events
and from the previews' addresses, so it already works with radios.

## 2. Rulings

- **4901 — Nine choices become radio cards.**
  - **Which.** `background`, `font`, `heading_font`, round 88's `heading_style`, `corners`,
    `card_style`, `buttons`, `pattern` and `edge`. That is the critique's eight, plus round 88's
    headings, which sits between the two fonts and would be the one word list left among
    pictures.
  - **Which stay selects, and why:**
    - `header`: round 85's note hangs on `#id_header option[value="second"]:checked`, and its
      three values name colours plainly. A later round can give it the same widget;
    - `dark_mode`: the previews' headings hang on `:has(#id_dark_mode option…)`;
    - `motion`: it cannot be drawn still;
    - `text_size`, `layout`, the cover's and welcome's fields, round 87's `session_tint`.
  - **Ruling 566 is reversed for `card_style`.** Its reason is answered by 4906.
- **4902 — Names, values and what is posted stay the same.**
  - **What changes.** Only the widget. The model, the choices, `Meta.fields`, the posted names
    and values do not change. There is no migration and no new look-code prefix.
  - **What therefore needs nothing:** look codes, saved styles, earlier looks, plans,
    «Compare», the thumbnails, «Try a new look» and round 86's sheet.
  - **The test.** A POST of every value of every converted field saves it and shows it checked
    again.
- **4903 — The markup: a fieldset with a legend, in Django's widget templates.**
  - **The widget.** A new `ChoiceCards(forms.RadioSelect)` in `theming/forms.py`, with two
    templates, `theming/widgets/choice_cards.html` and `choice_card.html`. A field renders as:

    ```html
    <fieldset class="look-choices" id="id_corners" data-field="corners" tabindex="-1"
              aria-describedby="id_corners_helptext">
      <legend>Ecken:</legend>
      <div class="look-choices-row">
        <label class="look-choice" for="id_corners_0"><input type="radio" name="corners"
          value="square" id="id_corners_0" checked><span class="look-sample" data-value="square"
          aria-hidden="true"></span><span class="look-choice-name">Eckig</span></label>
        …
      </div>
    </fieldset>
    ```

  - **The bound field.** A small `BoundField` subclass serves the nine. Ruling 300's
    `LabelWithId` is the precedent of a bound-field class for a group. It does three things:
    - `label_tag()` returns nothing, so the admin's `fieldset.html` prints no second name
      beside the legend;
    - `id_for_label` returns the field's `auto_id`, so the admin's help block keeps
      `id="id_corners_helptext"` (Django gives a radio group none);
    - it hands its `legend_tag()` to the widget.

    `aria-describedby` is written only when the field has help. The pattern's notes of
    Ruling 264 and round 85 are part of that help, so they describe the group as they
    described the select.
  - **What stays.** `{{ block.super }}`, the admin's `fieldset.html` and the readonly view for
    viewers.
  - **`pick.js` is not changed.** The id and `tabindex="-1"` sit on the fieldset, so its ids
    (`id_background`, `id_card_style`, `id_heading_font`) now name the fieldset, and a click in
    a preview still scrolls to it and focuses it.
  - **The fieldset counts.** Ruling 1324's tests counted «one `<fieldset>` per section». They
    now count `<fieldset class="module`.
- **4904 — Keyboard, screen readers and size.**
  - **The keys.** The radios are native and visible. Tab enters a group on the checked radio,
    the arrow keys move and choose, and Tab leaves it: as quick as a select. Each arrow step
    is a change, so the preview follows (round 93), 300 ms after the last step.
  - **The names.** Each radio is named by the option's words; the sample is `aria-hidden`.
    The group is named by its legend and described by the help. This is tested in Chromium's
    accessibility tree.
  - **Focus.** `.look-choice:has(:focus-visible)` gets a 2 px `var(--body-fg)` outline, 2 px
    off the card, besides the radio's own ring.
  - **The chosen card.** A 2 px `var(--body-fg)` border and the name in bold, besides the
    radio's dot: never colour alone. The other cards get 1 px `var(--border-color)`.
  - **Size.** Each card is at least 44 × 44 px; the sample is 56 × 36 px.
  - **Layout.** The legend sits where the admin puts labels. From 768 px it is in the 160 px
    column, with the fieldset a two-column grid; below that, it sits above the cards. Cards
    wrap.
  - **Forced colours.** Borders and names follow the system colours, and the chosen card's
    border is `Highlight`. Only the sample keeps its colours (`forced-color-adjust: none`),
    because it is a picture.
  - **Dark admin.** The cards use the admin's variables. The samples are the club's light page
    in small, so they look the same on a dark admin.
- **4905 — The samples: CSS only, in the club's saved colours.**
  - **The sheet.** A new `theming/static/theming/choices.css`, linked after `look-thumb.css`
    for editors only (viewers see no cards). Cap: 5,000 bytes, pinned in
    `tests/test_choice_cards.py`. It uses `look-thumb.css`'s `@font-face` families (Nunito,
    Literata, Figtree, Atkinson) and the existing `patterns/`, `edges/` and `textures/` files.
    No script draws anything.
  - **The colours.** A helper `choice_colours(look)` in `theming/thumbs.py` computes them as
    `look_thumb` does, from the same palette (`build_palettes`, `button_tint`, `header_of`,
    dark when the look is always dark). The server sets them once, as custom properties
    `--lc-…` on `.look-choices` in the editor's inline style:
    - page, card, text, line and club colour, and the colour on the club colour;
    - the tinted button's fill;
    - the band and the pattern's tone for each header value;
    - the tinted page and the two glows.
  - **Not live.** Like every style picture, the samples show the saved colours. A colour
    changed but not saved shows in the previews, not in the samples.
  - **What each sample draws:**

    | Field | Sample |
    |---|---|
    | Background | a little page: plain, tinted, the two glows, or the paper grain (`textures/paper.svg`) |
    | Font | «Aa» in the face (Standard in the system stack) |
    | Font for headings | «Aa» bold in the face; «Wie der Text» in the checked text font, via `:has(#id_font input[value=…]:checked)` |
    | Headings (round 88) | «Aa»; larger and heavier; «AA» spaced, as round 88's three values |
    | Corners | a card whose radius scales the pages' 4/10/18 px down to 2/5/9 px |
    | Cards | a card on the page: soft shadow, outlined, bold (as `look-thumb.css`'s `thumb-outline` and `thumb-bold` draw them) |
    | Buttons | a bar in the club colour: filled, tinted, outlined, bold (as the pages draw them, Ruling 3930) |
    | Pattern | the band in the colour the header select chooses, via `:has(#id_header option[value=…]:checked)`, with the pattern as a mask, drawn as the pages draw it (a left-out pattern gives a plain band, beside its note) |
    | Edge | a club-colour band cut by the edge's shape (`edges/*.svg` as masks) |

  - **Cross-links.** Cards and buttons take the checked corners' radius via `:has()`. Without
    `:has()` they keep the saved corners' radius, which the server sets.
  - **Rejected: a whole thumbnail per option.** `look_thumb({**saved, name: value})` per
    option would reuse `look-thumb.css` and add no drawing CSS. But the difference between
    options would be a few pixels of a 64 × 44 picture. A sample draws only the part that
    differs.
- **4906 — The three scripts learn radio groups.**
  - **`appearance-admin.js`:**
    - the per-field listener loop becomes two listeners on the form, for `input` and `change`,
      that reload when `looks.includes(e.target.name)`;
    - the styles' check reads `[...fields[name]]` instead of `.options`, since a select and a
      `RadioNodeList` both iterate their choices;
    - measured on today's file, this is 20 bytes less. The cap stays at 17,600;
    - the `pageshow` loop already handles radios;
    - `fields.dark_mode` and the colour boxes stay a select and text boxes.
  - **`look-mix.js`:** the option lists read `[...fields[name]]` for a field with a length,
    and `put` dispatches on the checked radio of a group. Round 93's deleted line (47 bytes)
    pays for it, so the cap stays at 8,350.
  - **`look-code.js`:** `read` iterates `[...form.elements[n]]`, and the apply dispatches on
    the checked radio of a group. The cap goes from 3,900 to 3,950: round 88 leaves about 21
    bytes, which is not enough.
  - **Not changed:** `pick.js`, `compare.js` and round 93's `preview-shows.js`.
  - **The event.** A group fires `change`, as a select does.
  - **The node tests.** The harnesses of all three get a radio-group stand-in (iterable, with
    `.value`, without `options` and without listeners), and each test runs with a select and
    with a group.
- **4907 — «Wirkung» is a shortcut, not a setting.**
  - **What it writes.** A set writes five fields that exist: `corners`, `card_style`,
    `buttons`, `edge`, `pattern`. There is no new field, no `LOOK` entry, no migration and no
    code prefix.
  - **What it leaves alone, and why:**
    - the header: the club's own band colour and round 85's three-way choice;
    - motion: some visitors are bothered by it, and a club chooses it on purpose
      (Ruling 1301);
    - the headings: «Try a new look» leaves them alone too (Ruling 4344);
    - colours, letters and background: the ready-made styles' job.
- **4908 — The four sets.**

  | Set | Corners | Cards | Buttons | Edge | Pattern |
  |---|---|---|---|---|---|
  | Ruhig (Calm) | square | outline | filled | straight | none |
  | Freundlich (Friendly) | soft | soft | filled | curve | dots |
  | Verspielt (Playful) | round | bold | bold | wave | confetti |
  | Sportlich (Sporty) | square | bold | bold | slant | none |

  - **Ruhig has filled buttons, not the critique's outlined ones.** The same critique found
    that outlined main buttons look disabled in dark mode (finding 5) and that the phone's one
    call to action stops standing out with them (finding 7). A set must not lead there.
  - **«Sportlich» replaces the critique's «Klar»** (soft, outlined, filled, straight, none).
    Klar differs from Ruhig in the corners only, and from the default in the cards only: it is
    not a feel of its own. Sportlich is the loud bold of team sites: square corners, bold cards
    and buttons, a slanted edge.
  - **Bold buttons only with bold cards** (Ruling 3939) holds in every set.
  - **With a light header,** the edge and the pattern do not show, as their help says. The
    sets still set them, so they show once the header is coloured.
- **4909 — Where the sets sit.**
  - **Place.** In the «Vorlagen» section, right after the ready-made styles' row:
    - an `h3` «Wirkung»;
    - one line of help;
    - a row (`role="group"`, named by the heading and described by the help) of four
      `<button type="button" class="appearance-preset" aria-pressed="…">`, each with
      `look_thumb({**saved, **set})` and its name;
    - then «Wie vorher» (4911).
  - **Who sees it.** Editors only, and only once `feel.js` runs.
  - **Not under «Formen und Kopfzeile», as the critique put it.** A set is a whole-look
    shortcut like the styles above it: a style and a feel are two clicks side by side.
    `{{ block.super }}` also cannot take a row inside a fieldset without a script moving it,
    which is the placement round 93 just undid.
  - **No «passt zu» line under each style** (critique item 4). The two rows are next to each
    other, the app cannot judge which feel suits which colours, and it would add nine lines of
    text.
- **4910 — Pressing a set.**
  - **Writing.** `feel.js` writes each of the five fields that differs as a hand would: it
    sets the group's `.value` and dispatches `change` on the checked radio. The previews
    reload once after 300 ms. Round 93 shows the top of the page when three or more fields
    changed, and the part otherwise.
  - **`aria-pressed`.** True on the set equal to the form's five fields, false on the others.
    It is synced:
    - on the form's `input` and `change`;
    - after any click in the «Vorlagen» section, because the ready-made styles set the corners
      without events;
    - on `pageshow`.
  - **The pressed look.** As the page switch's: a 3 px border and bold, not colour alone.
  - **A style after a set.** A ready-made style still sets the corners; the last press wins,
    and the pressed state follows.
  - **No live region.** The pressed state is announced with the button.
- **4911 — Undo: «Wie vorher».**
  - **When it appears.** When a set is pressed while the five fields match no set, `feel.js`
    keeps those five values, and a fifth button «Wie vorher» appears after the four. It has a
    name and no picture, because an unsaved combination has no server thumbnail.
  - **What it does.** Pressing it writes the five back, as by hand.
  - **It stays.** It stays visible afterwards, pressed while the form equals it, so focus never
    lands on a button that has gone.
  - **One combination only:** the latest own one, with no stack. Changing a shape by hand and
    then pressing a set replaces it. Before the first press there is nothing to go back to,
    and no button.
  - **«Zurück» does not undo a set.** «Try a new look»'s «Zurück» still undoes mixes only; to
    it, a set's press is like a change by hand. Critique item 3 asked for «Zurück» to undo a
    set. That would tie two scripts together, `look-mix.js` has no bytes for it, and its words,
    «Das Erscheinungsbild von vorher ist zurück», speak of mixes. «Wie vorher» sits where the
    press happened.
- **4912 — How the rest sees a feel.**
  - **«Try a new look»** draws shapes as today; its frozen 1,200-draw digest does not move.
    «Behalten: Formen und Kopfzeile» keeps the five, so a chosen feel survives a mix.
  - **Plans, styles, codes, «Compare» and the sheet** see five ordinary values.
  - **«Zuletzt verwendet»** (round 93, 4810). When a look's five shape values equal a set and
    any of them differs from the saved look, the label names «Wirkung: Verspielt» as one part,
    in place of those shape fields, and it counts as one of the three. A look that differs
    only in its colours does not.
- **4913 — `feel.js`.**
  - **The file.** A new `theming/static/theming/feel.js`, linked for editors after
    `look-mix.js`. Cap: the built size rounded up to the next 100, at most 1,500 bytes. Its
    words come from the page.
  - **What node tests cover:** which set is pressed for a form, what «Wie vorher» keeps, and
    that nothing is written when nothing differs.
  - **A viewer,** or a form without one of the five fields: nothing runs, and the row stays
    hidden.
- **4914 — Words and tests.**
  - **New English, with German:**

    | English | German |
    |---|---|
    | "Feel" (the row's heading) | «Wirkung» |
    | "Corners, cards, buttons, edge and pattern in one click. Each can still be changed on its own below." | «Ecken, Karten, Schaltflächen, Rand und Muster mit einem Klick. Jede Einstellung lässt sich unten weiterhin einzeln ändern.» |
    | "Calm", "Friendly", "Playful", "Sporty" (context «feel») | «Ruhig», «Freundlich», «Verspielt», «Sportlich» |
    | "As before" (context «feel») | «Wie vorher» |
    | "Feel: %(feel)s" (context «earlier look») | «Wirkung: %(feel)s» |

    The options' names are today's messages. The sets' names live in `FEELS` in
    `theming/presets.py`, with `pgettext_lazy("feel", …)` and a `# Translators:` comment that
    names the five settings each sets. The implementer writes `tests/test_german_round94.py`,
    marked xfail.
  - **Members' pages byte for byte.** No members' template, sheet or script changes. The
    editor alone changes, so every pinned page hash holds.
  - **Re-pins, each named in §4:**
    - the «select» pins: `test_card_style.py`:141–147 (Ruling 566), `test_motion.py`:172–178
      if it counts radios on the whole page, and the select regexes in
      `test_appearance_admin`, `test_button_style`, `test_heading_font`, `test_paper`,
      `test_soft_glow` and `test_german_round59`, `61`, `67`, `84`;
    - `test_editor_sections.py`'s fieldset counts and its field-order test, which reads each
      name once;
    - `appearance-admin.js`'s SHA and length pins;
    - `test_earlier_looks.py`'s strings of the `.options` check;
    - the node harnesses of the three scripts.
  - **The tests:**
    - **Django:** the widget's markup for each of the nine (fieldset, legend, ids, `for`,
      `aria-describedby` only with help, the samples' `data-value`); POST round trips; a
      viewer's readonly words; `FEELS` (four sets, five keys each, values in the choices,
      bold buttons only with bold cards); the row only for editors, with its thumbnails;
      `choices.css`'s cap and its `@font-face` names matching `look-thumb.css`; the label
      «Wirkung: …» of 4912;
    - **Chromium** (`needs_chromium`):
      - keyboard: Tab to the checked card, arrows choose, and the preview follows;
      - the focus ring visible, its outline measured, at 1280 and 390;
      - every card at least 44 × 44;
      - the accessibility tree: a group named «Ecken:» and described by its help, radios named
        by their words;
      - forced colours: radios and names still visible;
      - pressing «Verspielt» sets the five, presses it, and shows the top of both previews;
      - «Wie vorher» brings the five back, stays, and is pressed;
      - a ready-made style after a set leaves no set pressed when the corners differ;
      - «Try a new look» and a pasted code still fill the radio groups;
      - Back in the browser (`pageshow`) still tells the previews;
      - axe on the editor, light and dark admin.

## 3. Builder check (Rulings 4921–4939) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read-only check of `r94-spec-draft.md` and `r94-plan-draft.md` against `wt/integ` (HEAD 0d30daf, round 85 built; rounds 86–88 as
specs, round 88 simulated in `bc94/patched/`). Binding over the draft where they differ. Evidence: `bc94/` (`rn.js` real DOM facts
about `RadioNodeList`; `proto.js` radio cards injected into the live editor, keyboard, accessibility tree, forced colours;
`enter.js`; `patched/*.js` measured script patches; `feel.js`, `choices.css` honest drafts; `test-select-hits.txt`).
Django 5.2.20, Chromium 1.63 via Playwright. Dev server only on 8748 (stopped).

Short answer: buildable, and the draft's script analysis is right (a radio group has no `options`, no `addEventListener`, no
`dispatchEvent`; the editor script would throw at its per-field listener loop and lose everything after it). Seven things in it are
wrong or missing: a `<fieldset>`/`legend` is the wrong container (it breaks the fieldset counts the draft meant to re-pin, and
`LabelWithId` already does the job); **Enter on a radio submits (saves) the whole form**; `feel.js` is 1,960 bytes, not 1,500;
`choices.css` is about 6,000, not 5,000; `choice_colours` should be built from `look_thumb`; the sample «Wie der Text» is words in
CSS and cannot be German; and «Wie vorher» can write a state the organiser never saw after «Try»/«Zurück» (4929).

### Answers to the seven questions (round 94 part)

4. **Every place that reads or listens to these fields.** (`form.elements.namedItem(name)` / `form.elements[name]` for a radio
   group is a `RadioNodeList`: iterable, `.length`, `.value` get **and set**; no `.options`, no `.type`, no `addEventListener`,
   no `dispatchEvent`. Measured in `rn.js`. `.value = "unknown"` leaves the old choice checked, where a select shows none.)

   | Where | What it does today | What it needs |
   |---|---|---|
   | `appearance-admin.js:95` `form.elements.namedItem(name)` | builds `fields` | nothing (a group is truthy) |
   | `:110` `previewUrl` `fields[name].value` | reads | nothing |
   | `:352–355` per-field `addEventListener("input"/"change")` | reload after 300 ms | **breaks**: TypeError aborts the script there, so the styles' buttons (`:367`), `pageshow` (`:399`) and the dark note never install. Replace by form-level listeners (4922) |
   | `:364` `fields.dark_mode.addEventListener` | note | stays a select |
   | `:380` styles' / earlier looks' buttons: `[...fields[name].options].some(...)` | checks the value is offered | **breaks** (`.options` undefined): iterate `[...fields[name]]` |
   | `:381` `fields[name].value = value` | set | works on a group; the previews are reloaded by the button's own `reloadPreviews()` |
   | `:399–413` `pageshow` | `form.elements` loop; a radio is `box`, compares `checked` to `defaultChecked`, dispatches `change` on **that radio** | works as written (two events: the newly checked one and the previously default one; `reloadSoon` debounces) |
   | `look-mix.js:71` `if (fields[name].options) options[name] = [...fields[name].options]…` | the option lists `draw()` uses (`has`, `pick`) | **breaks**: no list, so `draw` throws on `options.font.includes` |
   | `look-mix.js:99–107` `put` | `own.value !== …`, `own.value = …`, `own.dispatchEvent(...)` | `.value` works, `dispatchEvent` is **undefined on the group** → dispatch on the checked radio |
   | `look-mix.js:111,112` `fields[name].value` | reads the form | works |
   | `look-code.js:69` `make(names, n => form.elements[n].value)` | reads | works |
   | `look-code.js:79` `read`: `[...form.elements[n].options]` | pasted code check | **breaks** |
   | `look-code.js:88–92` apply | `field.value = …; field.dispatchEvent(...)` | `dispatchEvent` **undefined on the group** |
   | `look-code.js:77` `form.oninput = form.onchange = form.onclick` | recomputes the code | works (events bubble to the form) |
   | `compare.js` | reads only the frames' addresses | nothing |
   | `pick.js` (editor half) | `getElementById(id)`, `scrollIntoView`, `focus({preventScroll})`, `closest(".form-row")` | the three ids (`id_background`, `id_card_style`, `id_heading_font`) must sit on an element with `tabindex="-1"` (4921); the hint's `Object.values(FIELDS).some(getElementById)` still finds them |
   | `admin-picture.js`, `address.js`, others | other forms | nothing |
   | Inline CSS in `change_form.html` | `#id_dark_mode option…`, `#id_header option[value="second"]:checked` | both fields stay selects; no CSS reads the nine |
   | `preview-shows.js` (round 93) | names from `focusin` and the addresses | nothing |
   | Server: `_note_a_left_out_pattern(form, look)` writes `form["pattern"].help_text` | the note joins the help | works if `form["pattern"]` is the bound class of 4921 (set in `__init__`, as `remove_styles` is) |
   | «Compare», plans, saved styles, codes, thumbnails | server side or on addresses | nothing |
5. **Byte caps and the new files:** 4922 (scripts), 4924 (`choices.css`), 4930 (`feel.js`).
6. **The five fields and values** (corners, card_style, buttons, edge, pattern): 4927. «Wie vorher» and «Try»'s «Zurück»: 4929.
7. **Keyboard, screen reader, forced colours:** 4921, 4923, 4925.

### Rulings

- **4921 — The container: `div role="radiogroup"` named by the admin's own label (`LabelWithId`), not `fieldset`/`legend` (replaces
  4903).**
  - **Why not a fieldset.** (a) `tests/test_editor_sections.py` counts fieldsets: line 184 `html.count("<fieldset") == len(found)`
    («the first one too: no section without a heading») and lines 265/284 `len(fieldsets) == 9 / 8` with every fieldset a child
    of `.appearance-fields`. Nine nested fieldsets break all three; the draft's «count `<fieldset class="module`» fix is a
    workaround for a problem a `div` does not have. (b) Django 5.2's admin `fieldset.html` has no `legend` logic: it prints
    `field.label_tag` then `field.field`, so the draft's `BoundField` had to suppress `label_tag()` and smuggle `legend_tag()` into
    the widget. (c) The admin's `fieldset { border-top: … }` base rule would need resetting inside every row.
  - **What to build.** `class ChoiceCards(forms.RadioSelect)` with `template_name = "theming/widgets/choice_cards.html"` and
    `option_template_name = "theming/widgets/choice_card.html"`, the precedent being `signups/groups.py` `NamedBoxes` /
    `signups/widgets/category_boxes.html`. The group is
    `<div class="look-choices" id="id_corners" data-field="corners" role="radiogroup" aria-labelledby="id_corners_label"
    tabindex="-1" [aria-describedby="id_corners_helptext"]>`; the admin keeps printing its own `<label>` (so the 160 px label
    column and the stacking below 768 px come free, and the draft's «legend in a two-column grid» CSS goes), now with
    `id="id_corners_label"` and **no `for`** (Django's `RadioSelect.id_for_label` returns `""` for the group, so it never had one;
    a `for` pointing at a `div` would be wrong). Use `LabelWithId` as `bound_field_class` for the nine, set in
    `AppearanceForm.__init__` like `remove_styles`, **plus** one property: `id_for_label` returns `self.auto_id`, so the admin's help
    block keeps `id="id_corners_helptext"` (`fieldset.html` prints that id only `{% if field.field.id_for_label %}`). Nothing
    else in the bound field.
  - **`aria-describedby`** only when the field has help (the pattern's note of Ruling 264 and round 85 are part of that help).
  - **Cards.** `<label class="look-choice"><input type="radio" name="corners" value="soft" id="id_corners_1" checked>
    <span class="look-sample" data-value="soft" aria-hidden="true"></span><span class="look-choice-name">Weich</span></label>`. The
    label wraps the radio, so a click anywhere on the card chooses it.
  - **Viewers** keep the read-only text (no widget is rendered for a `readonly_field`).
  - **Tests that still pass unchanged because of this choice:** `test_editor_sections` fieldset counts and heading regexes,
    `test_second_colour.py:362` (`id="id_background"` is still the container's id, in order).
  - **Re-pin list** in 4932.
- **4922 — The three scripts: exact patches, measured (replaces 4906's sizes).** Patched copies are in `bc94/patched/`.
  - **`appearance-admin.js`.** Replace
    ```js
    for (const name of looks) {
      fields[name].addEventListener("input", reloadSoon);
      fields[name].addEventListener("change", reloadSoon);
    }
    ```
    by
    ```js
    for (const type of ["input", "change"]) {
      form.addEventListener(type, (e) => looks.includes(e.target.name) && reloadSoon());
    }
    ```
    and `[...fields[name].options].some(` by `[...fields[name]].some(` (a `<select>` and a `RadioNodeList` both iterate their
    choices; checked in Chromium). `accent` (a text box in `looks`) still reloads on `input` and `change`; the colour picker has no
    name and keeps its own listener. **Measured: round 87 + 88 simulated 17,576 → 17,556 after this patch (20 bytes less, as the
    draft says). The cap 17,600 stays.**
  - **`look-mix.js`.** `if (fields[name].length) options[name] = [...fields[name]].map((o) => o.value);` (a text box has no
    `length`; a select and a group do) and in `put`
    `(own.options || !own.length ? own : [...own].find((r) => r.checked)).dispatchEvent(new Event(own.length ? "change" : "input", { bubbles: true }));`.
    **Measured: 8,321 → 8,274 after round 93's deleted line → 8,329 after this patch.** The cap 8,350 stays (21 bytes spare);
    `test_the_script_leaves_the_forms_handlers_alone` still holds (no `.onX =`).
  - **`look-code.js`.** `read` uses `[...form.elements[n]].some(`, and the apply loop dispatches as `put` does (the same
    expression with `field`). **Measured: 3,825 → 3,878 after round 88's `look4/` → 3,940 after this patch.** The cap goes
    to **3,950** (10 spare), as the draft says; the draft's «about 21 bytes» of room was right to say it is not enough.
    The cap is pinned in four places that move: `test_button_style.py:294`, `test_look_code.py:597`,
    `test_look_on_a_phone.py:861` (`test_the_scripts_cap_is_3900_bytes`, rename), `test_previews_follow_the_form.py:390`.
    If the builder would rather keep 3,900, 40 bytes of comments are the only candidates; the decision is: raise to 3,950.
  - **The event.** A group's event is a `change` on the **checked radio**, bubbling (what a hand does); every consumer reads
    only `e.target.name` or the bubbling to the form. `pageshow` already does the same.
  - **Round 88 order.** Round 88 lands first (`look4/`, `heading_style` in `looks`), so the re-pins of 4922 are on top of it.
- **4923 — Enter on a card would save the page (new).**
  - **Measured (`enter.js`):** pressing Enter on a focused radio **submits** the form (implicit submission); Enter on a `select`
    does not. So a keyboard user who presses Enter on a card to «choose» it saves the whole Appearance with whatever else is
    unsaved. Ruling 1342 already stops this for «Try»'s tick boxes.
  - **Ruling.** One line in `feel.js` (editors only, so the cards and the guard come together):
    `form.addEventListener("keydown", (e) => e.key == "Enter" && e.target.type == "radio" && e.preventDefault());`
    placed before the early return for a missing field. The existing editor checkboxes keep their old behaviour (not in this
    round). Test: Chromium presses Enter on a checked card and asserts no navigation / no `submit` event; and the guard is
    in the file (node).
  - **No inline `onkeydown`.** No template in the project uses inline handlers.
- **4924 — The samples (4905, with changes).**
  - **`choice_colours(look)` is built from `look_thumb`**, not from the palette again. `look_thumb(values)` already returns the
    saved look's page, band, line, card, text, accent, glows and radius as `--thumb-*`, but it only emits `fill`/`ring`/`drop`
    for the look's own button style and `glow-*` only for a glow background. `choice_colours` calls it for the variants it needs
    (one per button style, one per header value, tinted and glow backgrounds), merges the colours, and renames `--thumb-*` →
    `--lc-*`. Python test: every colour equals the one `look_thumb` gives for the same look, and a left-out pattern is plain.
  - **Where.** Set once on each `.look-choices` (or on the editor's inline style, outside the `@container` block, so
    `WIDE_SHA256` holds: assert it).
  - **No words in CSS.** The draft's «Wie der Text» sample for the heading font is a CSS `content:` string: German only and not
    translatable. The heading font's «same» sample is «Aa» in the checked text font (via `:has(#id_font [value=…]:checked)`), no
    letters of words. «AA» for the capitals' sample is a glyph pair, allowed.
  - **Cap.** An honest draft of `choices.css` (all nine samples, focus, checked, forced colours, the `:has()` cross-links for
    heading font / cards / pattern, readable formatting) is **5,964 bytes** (`bc94/choices.css`, incomplete: dark pages,
    narrow widths). The draft's 5,000 is not honest. Cap: the built size rounded up to the next 100, **at most 6,500**.
  - **Fonts.** `look-thumb.css` already declares Nunito, Literata, Figtree and Atkinson; `choices.css` links after it and
    declares nothing (a test asserts the four names appear in `look-thumb.css` and that `choices.css` has no `@font-face`).
    `look-thumb.css` is 3,790 of 3,800 and is not touched. `url(...)` in `choices.css` are relative to `theming/`
    (`textures/paper.svg`, `patterns/*.svg`, `edges/*.svg` exist: confetti, dots, waves; curve, slant, wave; paper, paper-dark).
  - **Pattern values.** The choices are `none`, `dots`, `waves`, `confetti` (four); the draft's table omits `waves`.
- **4925 — Keyboard, names, forced colours, size (4904, measured).** Prototype: `radiogroup` of two fields injected in the
  live editor at 1280 × 900 (`proto.js`, `proto-light.png`, `proto-forced.png`).
  - **Keyboard.** Tab from the field before (`text_size`) lands on the **checked** card of the group, Tab again on the checked card of the next group (`corners=soft`, then `card_style=bold` in the run);
    ArrowRight/Down moves and chooses, wraps from the last to the first, Tab leaves, Shift+Tab returns to the checked card. Each
    arrow step is a `change`. Home/End do nothing (native).
  - **Accessibility tree** (`locator.ariaSnapshot()`): `radiogroup "Ecken:"` with `radio "Eckig"`, `radio "Sanft" [checked]`,
    `radio "Rund"`. The admin's label text also appears as a separate text node «Ecken:» (as `NamedBoxes` does today); not
    changed. Browse mode may announce the label once as text and once as the group's name; accepted, as for `NamedBoxes`.
  - **Forced colours** (`emulateMedia({forcedColors:"active"})`): radios, names and borders show in system colours; the checked
    card's `border-color:Highlight` and bold name are visible; the sample with `forced-color-adjust:none` keeps its colours.
  - **Focus.** `.look-choice:has(:focus-visible){outline:2px solid var(--body-fg);outline-offset:2px}` (draft stands) plus the
    native radio ring. **Targets** 44 × 44 for the card (`min-block-size:44px`, `min-inline-size:4.5rem`); the radio inside is
    13 px but the label is the target (WCAG 2.5.8).
  - **Not colour alone:** the checked card has a 2 px border and bold name besides the dot (draft stands).
  - **Layout, honest.** At 1280 × 900 the group's room beside the admin's 160 px label is about 330 px, so three 4.5rem cards
    fit and the rest wrap (the prototype's «Ecken» wrapped to 2 + 1). The nine groups add roughly **15 rows of ~108 px against
    nine one-line selects: about +1,100 px on a 6,900 px page** (an estimate from the prototype, not a measurement of the finished
    page). Accepted; the label column is kept so a later round can drop it if it feels long.
  - **Dark admin.** Variables of the admin; the samples are the club's page in small and look the same on both.
- **4926 — Back button / `pageshow` (checked).** `form.elements` includes the radios individually; the existing loop dispatches
  a bubbling `change` for each radio whose `checked` differs from `defaultChecked`, so no change to it. A Chromium test
  restores a changed group after Back and asserts the previews' address changes.
- **4927 — «Wirkung» sets: the five fields and values are real (answers question 6).**
  - **Names** `corners`, `card_style`, `buttons`, `edge`, `pattern` are in `LOOK` and in the form; round 88 only adds
    `heading_style`. **Values** (models.py): corners `square/soft/round`; card_style `soft/outline/bold` (the value is
    `outline`, the label «Outlined»); buttons `filled/tinted/outlined/bold` (`bold` and `outlined` are the values; the draft
    writes «outline» only for the cards); edge `straight/curve/slant/wave`; pattern `none/dots/waves/confetti`. The draft's
    table uses only values that exist: Ruhig `square/outline/filled/straight/none`; Freundlich `soft/soft/filled/curve/dots`;
    Verspielt `round/bold/bold/wave/confetti`; Sportlich `square/bold/bold/slant/none`.
  - **Bold buttons only with bold cards** holds in every set; a test asserts it for `FEELS` as the draft says.
  - **Known weakness, not a blocker.** With the default light header (the common case) the edge and the pattern do not show
    (their help says so), so for most clubs two of the five fields of a set are invisible until the header is coloured.
    Ruling: keep the draft's decision (a set never changes the header). The help line says it:
    «… Rand der Kopfzeile und Muster zeigen sich bei farbiger Kopfzeile.» (4933).
  - **Thumbnails.** `look_thumb({**saved, **set})` draws the card's radius and outline/bold, the button bar's fill/line/shadow
    and the band's edge (4 px mask); it does not draw the pattern. The four thumbnails therefore differ by a few pixels; the
    **name** is what a reader uses. Kept as the draft has it.
- **4928 — Placement: after «Zuletzt verwendet», before «Try a new look» (changes 4909).** The template's section holds
  ready-made styles, «Ihre Stile», «Zuletzt verwendet»; the draft puts «Wirkung» **between** the ready-made row and «Ihre
  Stile», splitting three «start from a saved look» rows. Ruling: the three saved-look rows stay together and «Wirkung» is the
  last block of that section (an `h3`, one line of help, the row), directly above round 93's «Try» box, so the two «change the
  feel» tools sit together. Heading levels: `h3` like its siblings.
- **4929 — «Wie vorher» and «Try»'s «Zurück» (answers question 6; replaces the visibility of 4911).**
  - **Is it a real undo?** Yes for the five fields of the last press, one level, and nothing else (the header, motion, colours,
    letters are not written by a set). It writes by `put`, so the previews follow.
  - **The cross-case the draft misses.** «Try» stores, per press, the old values of its free groups (shapes include all five
    plus the header) and «Zurück» writes them back, whatever a set did in between. Sequence C: «Try» (stack: shapes X) → press
    «Verspielt» (`before` = Y, the mixed shapes) → «Zurück» writes X over the set → «Wie vorher» is still offered and would write
    Y, the mixed shapes, onto the pre-«Try» colours and letters: a combination the organiser never saw. The other orders
    (set → «Try» → «Zurück» → «Wie vorher») are coherent, because «Zurück» restores the post-set state.
  - **Ruling.** Keep one remembered combination, and show «Wie vorher» only while the five fields **equal the remembered
    combination or the last pressed set**; otherwise hide it (the memory is kept, so it comes back when the form returns to
    either). Pressed while equal to the remembered combination. Since it is only hidden when the form has moved on by some other
    means, the focus can only be on it while the form equals one of the two, so «focus never lands on a button that has gone»
    still holds. +40 bytes in `feel.js` (4930).
  - **«Zurück» does not undo a set** (draft stands, with the reasons); «Try» with «Formen und Kopfzeile» kept leaves the five
    alone, so a chosen set survives; the 1,200-draw digest is unaffected (the sets write after `put`, `look-mix.js` is only
    read-adapted).
- **4930 — `feel.js`: size, design, tests (replaces 4913's cap).**
  - **Measured.** A complete version (`bc94/feel.js`: the guard of 4923, `put` as in `look-mix.js`, `sync`, the press, «Wie vorher»,
    form `click`/`input`/`change` and `pageshow` sync) is **1,961 bytes with comments**; about 1,600 without. With 4929's
    visibility rule about 2,000. The draft's 1,500 forces the builder to drop the guard or the comments. Cap: **the built size
    rounded up to the next 100, at most 2,100.**
  - **Linking.** Editors only, `defer`, after `look-mix.js`. It uses `addEventListener` only (Ruling 1326).
  - **Data.** The four buttons carry `data-corners … data-pattern` from `FEELS` (names with underscores are fine:
    `data-card_style`, as `data-second_colour` today); «Wie vorher» is the last `<button>` in the row, `hidden`.
  - **Pressed sync** on the form's `input` and `change`, after any click in the form (`setTimeout`, because the ready-made styles
    set the corners with no event), and on `pageshow`.
  - **Viewers / forms without the five:** nothing runs; the row stays `hidden`.
  - **Node tests:** which set is pressed for a form; «Wie vorher» keeps the latest own combination; nothing is written when nothing
    differs; the guard; hidden/visible per 4929.
- **4931 — Earlier-look label «Wirkung: …» (4912 stands).** A row's five shape values equal a set and at least one differs from the
  saved look → one part «Wirkung: Verspielt» in place of those fields; it counts as one of the three of round 93's rule and sits at
  `corners`' position in `_EARLIER_ORDER`. A row that differs only in colours does not get it. `FEELS` lives in `presets.py`
  with `pgettext_lazy("feel", …)`.
- **4932 — Existing tests to update (complete as far as grep and reading show).**
  - **Selects turned into cards** (the widget is no `<select>`, the label has no `for`, the names appear several times):
    - `tests/test_card_style.py::test_the_select_follows_the_corners_in_shapes_and_header` (the `names` slice ends in
      `["corners","card_style","buttons"]`, the `<select name="card_style">` regex, `'<option value="soft" selected>'`, and the
      `type="radio"` line from Ruling 566, which the ruling reverses);
    - `tests/test_motion.py::test_the_select_follows_the_card_style_in_shapes_and_header` (`names`; `'type="radio"' not in …` at
      line 178);
    - `tests/test_button_style.py::test_the_select_follows_the_cards_in_shapes_and_header` (`<select name="buttons">`,
      `<label class="required" for="id_buttons">`);
    - `tests/test_heading_font.py::test_the_editor_shows_the_field_right_after_the_font` (`names`, `for="id_heading_font"`,
      `<select name="heading_font">`, `aria-describedby="id_heading_font_helptext"` now on the group),
      `::test_the_font_select_offers_the_same_names_in_the_same_order` (font select), `::test_save_reload_and_one_spelling`
      (the `classic` selected assertion);
    - `tests/test_appearance_admin.py::test_the_pattern_select_follows_the_header_with_its_help` (names; select; `none` selected;
      `aria-describedby`), `::test_a_pattern_the_club_colour_drops_gets_a_note_under_the_field` (the help `id` stays
      `id_pattern_helptext`; its `aria-describedby` check moves to the group);
    - `tests/test_paper.py::test_the_editor_offers_and_saves_it`, `tests/test_soft_glow.py::test_the_editor_offers_and_saves_it`
      (background select regex);
    - `tests/test_german_round59.py::test_the_third_background_is_german`, `test_german_round67.py::test_the_fourth_background_is_german`,
      `test_german_round61.py::test_the_field_its_shapes_and_its_help_are_german` (edge), `test_german_round84.py::test_the_field_its_styles_and_its_help_are_german`
      (buttons) — they read option words from a `<select>`; read them from the cards' names;
    - field-order tests that read `names` from the HTML and now see each group several times:
      `tests/test_editor_sections.py::test_the_page_names_its_fields_in_the_new_order` (dedupe with `dict.fromkeys`),
      `tests/test_dark_mode_editor.py::test_the_select_closes_the_colours_with_its_help` (`accent, second_colour, background, …`),
      `tests/test_text_size.py::test_the_editor_shows_the_field_last_among_the_letters`,
      `tests/test_picture_cards.py::test_editor_shows_layout_select_after_pattern_with_help`.
  - **Script pins** (all on top of round 88's re-pin): `appearance-admin.js` length and `SCRIPT_SHA256`
    (`test_button_style.py:906`, `test_card_style.py:703/795`, `test_editor_sections.py:214/403`, `test_header_edge.py:743`,
    `test_motion.py:546/644`, `test_own_styles.py:463/564`); the source-string pins
    `test_dark_mode_editor.py:116` («for (const name of looks) {\n    fields[name].addEventListener»),
    `test_heading_font.py:749`, `test_text_size.py:351` (the same line) and `test_earlier_looks.py:386/398`
    («[...fields[name].options].some(»); the look-code cap in the four places of 4922; `look-mix.js`'s pins stay (8,350).
  - **Node harnesses** that fake the form with `options` and learn a radio-group stand-in (iterable, `.value`, `.length`,
    **no** `options`, **no** listeners; its radios have `checked` and `dispatchEvent`) and run each test with a select and with a
    group: `tests/test_look_mix.py` (`PAGE`, line ~459 `elements[name] = node({ …, options … })`),
    `tests/test_look_on_a_phone.py` (~877) and `tests/test_previews_follow_the_form.py` (~332) for `look-code.js`, and the
    `theEditor` harness in `tests/test_compare_saved_look.py` if it builds `fields` for `appearance-admin.js`.
  - **Unchanged on purpose:** `test_header_second.py` (header stays a select; `selectOption("#id_header")`),
    `test_always_dark.py` and `test_dark_mode_editor.py`'s dark_mode checks, `test_editor_sections.py`'s fieldset counts and
    heading regexes, `test_second_colour.py:362`, `test_point_at_the_preview.py` (nine ids; the three on the groups still resolve),
    `site.css` and `signup-bar.css` SHA pins, every members' page hash in `tests/test_card_style.py`.
  - **New:** `tests/test_choice_cards.py` (widget markup per field, `aria-describedby` only with help, POST round trip of every
    value, a viewer's text, `FEELS`, caps, fonts, `choice_colours` = `look_thumb`, no words in the CSS: no `content:"` with a
    letter run except «Aa»/«AA»), `tests/test_german_round94.py` (xfail).
- **4933 — Words.** Strings as the draft's table, with two changes: the set help names the header's edge as the field is named in
  German, «Ecken, Karten, Schaltflächen, Rand der Kopfzeile und Muster mit einem Klick. Jede Einstellung lässt sich unten
  weiterhin einzeln ändern. Rand und Muster zeigen sich bei farbiger Kopfzeile.» (English: «Corners, cards, buttons, the header's
  edge and pattern in one click. Each can still be changed on its own below. The edge and the pattern show with a coloured
  header.»); and «Feel» → «Wirkung» stays. «Ruhig», «Freundlich», «Verspielt», «Sportlich», «Wie vorher», «Wirkung: %(feel)s»
  as the draft. Formal «Sie» is not needed in these labels. The cards' names are today's option words; no new option strings.
- **4934 — Ruling 566 is reversed for `card_style`**, and by the same rule for the other eight. The reason it gave (scripts read
  `.options`) is answered by 4922. Test names above carry the reversal; their docstrings cite 566 and 4921.
- **4935 — Security, emails, members' pages.** POST names/values are unchanged (CSRF unchanged; the posted field set is the
  same). No GET changes state. No email (text or HTML) is touched. No members' template, `site.css`, `signup-bar.css` or script
  changes: every pinned page hash holds. The editor alone changes.
- **4936 — WCAG 2.2 AA summary for the cards.** 1.4.1 (not colour alone: border + bold + the radio's dot); 1.4.11 (the 2 px
  `--body-fg` border/outline on the admin's background); 2.4.7/2.4.11 (outline 2 px, offset 2 px); 2.5.8 (the card ≥ 44 × 44);
  1.3.1/4.1.2 (radiogroup named by the label, radios named by their words, the sample `aria-hidden`); 1.4.12 (names wrap, cards
  do not clip); forced colours (4925); 320 px: cards wrap, nothing scrolls sideways (`flex-wrap`); Larger text is the admin's, not the
  club's. Contrast of the samples is not required (decoration, `aria-hidden`), but each sample's text («Aa») is the club's
  text colour on the club's card/page colour, which the palette already makes 4.5:1.
- **4937 — Cases the design meets.** A club with no second colour: `--lc-second` falls back to the club colour (the header
  `second` value is the pattern select's case only; the header select is untouched). Always dark: the samples use the dark
  palette through `look_thumb`'s `thumb-dark` logic (`choice_colours` calls it with the saved look). A look equal to none of the
  sets: no set is pressed. A series, a full or called-off session: not involved (the editor only).
- **4938 — Order and sizes.** Plan order stands (scripts first, with the stand-in and the failing tests; then the widget and
  bound field; then the samples; then «Wirkung»; then labels; then words). `appearance-admin.js` 17,556 (after 88), `look-mix.js`
  8,329, `look-code.js` 3,940 (cap 3,950), `feel.js` ≤ 2,100, `choices.css` ≤ 6,500, `look-thumb.css` untouched at 3,790.
- **4939 — Facts verified as true.** Ruling 566 and the reasons in §1; `LabelWithId` (`signups/groups.py`) and its use for
  `remove_styles`/`remove_plans`; the `NamedBoxes` template; `look-thumb.css`'s four `@font-face`s; `patterns/`, `edges/`,
  `textures/`; `pick.js`'s three ids; `form.oninput` ownership by `look-code.js`; Django 5.2's `Field.bound_field_class`; the
  `appearance-admin.js` saving of 20 bytes.

### What the main session decided

- **4940 — the builder check stands.** Rulings 4921–4939 are accepted in full: `role="radiogroup"`
  with a labelled group instead of fieldsets (4921), the caps measured (look-code.js 3,950,
  choices.css 6,500, feel.js 2,100), «Aa» as the font sample, «Wie vorher» only while it is
  honest (4929), «Wirkung» after «Zuletzt verwendet» (4928).
- **4941 — Enter does not save.** Saving the Appearance publishes it to every family at once, so
  a keyboard user's Enter on a focused card must not submit the form (4923); Space and the arrow
  keys choose as in any radio group. The guard is tested in Chromium.
- **4942 — compact cards.** The editor is long already (the critique measured 6,900 px). The
  cards sit in wrapping rows, each card at most 88 px tall with its sample and label, so that the
  editor grows by no more than about 600 px at 1280 px; the builder measures the page before and
  after and reports both numbers. If it grows more, the samples shrink before any field is
  dropped.
- **4943 — the heading font's «own» card (round 95, Ruling 5029).** Round 95 landed first: the
  heading font has a choice "own" that is always rendered and hidden when no file is stored (a
  hidden `<option>` today). As radio cards it stays in the form as a card whose `<label>` carries
  `hidden` without a file, so look-code.js `read` and the style and preset buttons still find the
  value; its sample is «Aa» in the club's own font when one is stored (the `@font-face` round 95
  writes), and its words are the ones round 95 gave the option. A hidden radio is not focusable and
  the arrow keys skip it. Tests: no file → the card is hidden and not reachable by keyboard; a
  file → the card shows, is chosen when the theme's choice is "own", and its sample uses the
  stored font. Round 95's select-based tests change to cards as 4932 does for the others.

## 4. Built (Rulings 4960a…)

Built on a51c06a (rounds 88–93 and 95 landed). Every size below was measured on that tree, not
taken from §2 or §3.

- **4960a — The three scripts (4922), on today's sizes.** The patches are 4922's, word for word.
  `appearance-admin.js` 17,576 → **17,556** (20 bytes less, as measured); its SHA and length are
  re-pinned in test_button_style, test_card_style (twice), test_motion (twice), test_editor_sections,
  test_own_styles (twice), test_header_edge, test_heading_style and test_session_picture_colours; the
  cap 17,600 stays. `look-mix.js` 8,330 → **8,385**: its cap is 8,400 since Ruling 4051c (4922's
  «8,350» and «8,274 → 8,329» are older figures), so nothing moves. `look-code.js` 3,878 → **3,940**;
  the cap goes to **3,950** in five places, not four: test_button_style, test_look_code,
  test_look_on_a_phone (`test_the_scripts_cap_is_3950_bytes`, renamed), test_previews_follow_the_form
  and test_heading_style, which 4922 did not list. Source-string pins moved: test_dark_mode_editor,
  test_heading_font and test_text_size (the form's listener line), test_earlier_looks
  (`[...fields[name]].some(`).
- **4960b — The harnesses.** test_look_mix's page runs every test twice, with selects and with radio
  groups (a `RadioNodeList` stand-in: iterable, `length`, `value` get and set, no `options`, no
  `dispatchEvent`; its radios fire), and asserts both give the same; a test whose start value a
  group does not offer runs with the select only. `Math.random` in that page is a seeded generator,
  so the two runs draw alike; the 1,200-draw digest is unchanged. look-code.js's paste is tested
  with both in test_choice_cards; the other look-code harnesses read only `.value` and stay.
  appearance-admin.js has no node harness, and `theEditor` in test_compare_saved_look builds no
  fields: Chromium covers them.
- **4960c — The widget (4921, 4943).** `ChoiceCards(forms.RadioSelect)` with the two templates,
  `HeadingFontCards` for the own font, and `ChoiceCardsField(LabelWithId)` with `id_for_label` set
  in `AppearanceForm.__init__` for the nine. `use_fieldset = False`, so Django puts the help's id in
  the widget's attributes; the widget takes it off and puts it on the group only (a radio would
  otherwise inherit it). A stored value the version does not know checks the **first card**, as a
  select shows and posts its first option; a group with none checked would post nothing and the page
  could not be saved. Round 95's `HeadingFontSelect` is gone; its card carries `hidden` on the
  `<label>`, and the Translators note of «Your own font (none uploaded)» now says a code or a style
  can still choose it (the msgid is unchanged). Viewers keep the read-only words; no card, no
  choices.css, no colours, no feels.
- **4960d — Compact cards, measured (4942).** At first the samples were 56 × 36 px and the editor
  grew from **7,293 to 8,071 px** at 1280 × 900 (+778). As 4942 says, the samples shrank first:
  56 × 26 px, the card's padding 2 px. Each card is now 49 px tall (at least 64 × 44, at most 88);
  13 rows of cards at 1280. Final: **7,293 → 7,900 px at 1280 (+607)**, of which the nine groups
  about +370 and «Feel» about +240 (its section with margin); at 390 × 844 **11,895 → 12,413 px
  (+518)**. Nothing scrolls sideways at 1280, 390 or 320.
- **4960e — The samples (4924).** `choice_colours(look)` in thumbs.py renames look_thumb's colours
  to `--lc-*` for the saved look and its variants: each background's page, the glow's two, the tinted
  buttons' fill, each header's band. look_thumb gives no pattern colour, so a band's pattern tone is
  the pages' own (`theme_from(...).light.pattern`, or `.dark` for an always dark look); where the
  pages leave the pattern out (Ruling 264) it equals the band, so the sample is plain. The corners
  are 2, 5 and 9 px (`CHOICE_RADII`, the pages' 4, 10 and 18 px scaled to a 56 px sample; the
  thumbnails' 2/4/8 px are for a smaller card). The values the saved look gives (band, pattern,
  edge band, corners) are in the rule too, for a browser without `:has()`. One rule
  `.look-choices{…}` in its own `<style>`, after choices.css, which is linked **after** the editor's
  own `<style>` blocks (tests read the template's first `<style>` as the editor's); outside the
  `@container` block, WIDE_SHA256 holds. choices.css is **6,301 bytes, cap 6,400** (the built size
  rounded up); no `@font-face`, and no words: `content` is only `""`, «Aa» and «AA». Chromium
  quotes a family of several words and not one of one word; the test says so.
- **4960f — «Feel» is a section of its own (changes 4928's form, keeps its place).** 4928 makes it the
  last block of the saved looks' section with an `h3`. Built so, about 70 tests in 14 files failed:
  they read everything from «Recently used» to that section's end as the earlier looks' row, and
  the section as only ready-made styles. «Feel» is therefore
  `<section class="appearance-presets appearance-feel" aria-labelledby="appearance-feel-heading" hidden>`
  with an `h2`, **right after the saved looks' section (after «Zuletzt verwendet») and right above
  round 93's «Try a new look» box**, so the two tools that change the feel still sit together. An
  `h2` like «Try a new look»'s: the feels are not saved looks. A feel's name follows its picture as
  a ready-made style's does (no label span), so the tests that read «Recently used» labels across
  the page see only the earlier looks. The feel buttons are `appearance-preset appearance-feel-set`:
  the styles still apply, and tests that read buttons of the exact class `appearance-preset` (the
  ready-made styles, round 29) do not count the feels.
- **4960g — feel.js (4910, 4911, 4923, 4929, 4930).** **2,089 bytes, cap 2,100.** The Enter guard is
  the first listener, before the check for the five fields. «As before» keeps the five when a set is
  pressed while the form matches none (4911), shows while the form equals them or the last set
  (4929), pressed when it equals them. No module export (no bytes for it): the node tests run it
  on a fake page (the row, the form, groups or selects). The pressed set follows the form's
  `input`/`change`, a click in the form (`setTimeout`) and `pageshow`.
- **4960h — The earlier-look label (4931).** A row whose five shapes are a feel's, one of them
  apart from the saved look, names «Feel: Playful» once, at the corners' place in `_EARLIER_ORDER`,
  counted as one of the three. After a ready-made style's name, which explains the corners, the feel
  is named when one of the other four differs («Berry · Feel: Playful»).
- **4960i — preview-shows.js is not changed.** Its `focusin` reads `e.target.name`, which a radio
  has, or the row's `field-…` class, which the group pick.js focuses has, so a focused card shows
  its part as the select did. test_preview_shows' `change()` helper now chooses the radio of the
  value in a group, as a hand does; its tests are otherwise unchanged.
- **4960j — Tests that moved (4932).** Cards read as a select's options were, with
  `cards_of`/`field_names` in test_choice_cards: test_card_style and test_motion (the radio lines of
  Ruling 566 reversed, 4934), test_button_style, test_heading_font (three), test_heading_style,
  test_appearance_admin (two pattern tests), test_paper, test_soft_glow, test_own_font (the option
  helper reads the cards; round 95's typed-letter test now shows the letter chooses nothing and a
  code can still choose «own»), test_german_round12/20_23/28/41/59/61/67/84/88/95; field-order tests dedupe the
  names (test_editor_sections, test_dark_mode_editor, test_text_size, test_picture_cards).
  test_look_thumb's counts add the four feels' pictures and the nine looks choice_colours reads,
  per editor request. test_look_mix's place test: «Feel» between the saved looks and the box.
- **4960k — Words (4933).** New msgids: «Feel» (context feel), its help «Corners, cards, buttons,
  the header's edge and pattern in one click. Each can still be changed on its own below. The edge
  and the pattern show with a coloured header.», «Calm», «Friendly», «Playful», «Sporty» and «As
  before» (context feel), «Feel: %(feel)s» (context earlier look). German in
  tests/test_german_round94.py, expected to fail until the catalogue is written.

## 5. Review (Rulings 4961a…)

A read-only review on 3aa45a8 checked the cards with the keyboard, a screen reader's tree, forced
colours, 200 % zoom, 320 px, dark admin and axe. It also checked every script path that read a
select, the «Feel» row and the merged earlier-look labels. The merged labels (4861f, 4861g and
4931 together) are right in English and German. The rulings below are binding on the fix wave.

- **4961a — «As before» keeps the focus (High).** `put` in feel.js writes the five fields one at
  a time, and each `change` runs `sync` at once. Halfway the form matches neither the kept look
  nor the last feel, so the focused button is hidden and the focus falls to `<body>`. The next
  Tab then lands on «Try a new look». Fix: a `busy` flag around `put`'s loop, `sync` returns
  while it is set, and one `sync` follows the loop. No timer, since a timer would leave one frame
  with the wrong button state. Test in Chromium: after «As before», `document.activeElement` is
  still the button, no `blur` fired on it, and the next Tab reaches the first card of «Corners».
  feel.js's cap may rise to 2,200 bytes if the fix needs it.
- **4961b — The own-font card shows when it is the chosen one (Medium).** Without a file, a
  pasted code, a style or an earlier look with `heading_font=own` checks the hidden radio. The
  group then shows no chosen card, and the words «Your own font (none uploaded)» (Ruling 5061b)
  are neither shown nor read out. Fix in choices.css:
  `.look-choices .look-choice[hidden]:has(:checked){display:grid}` (or the card's own display
  value). Test in Chromium: a pasted code with `own` and no file shows the card, checked, named
  «Your own font (none uploaded)» in the accessibility tree; after an arrow key moves off it, it
  is hidden again and Tab skips it.
- **4961c — The cards keep to 4942 with a classic scrollbar (Low).** 4960d measured without a
  scrollbar. With one (wide visits keep it, Ruling 5121's harness), the editor at 1280 grows by
  766 px: Background, Buttons, Edge and Pattern each wrap one more row in their 280 px column.
  The fixer narrows the cards (for example `min-width:60px` with a 52 px sample, or a 2 px gap)
  until no group wraps more rows with a scrollbar than without, and measures again. The growth
  must stay at most about 600 px with the scrollbar, and every card at least 44 px tall. Report
  both numbers in §6.
- **4961d — The «Feel» help says only what is true (Low).** The pages draw the pattern on a
  light header too (base.html, measured), so «The edge and the pattern show with a coloured
  header» is wrong. New text: «Corners, cards, buttons, the header's edge and pattern in one
  click. Each can still be changed on its own below. The edge shows with a coloured header.»
  The German is written by the main session: «Ecken, Karten, Schaltflächen, Rand der Kopfzeile
  und Muster mit einem Klick. Jede Einstellung lässt sich unten weiterhin einzeln ändern. Der
  Rand zeigt sich bei farbiger Kopfzeile.» test_german_round94 gets the new strings, with the
  expected-failure mark until the catalogue has them.
- **4961e — A click in the preview focuses the chosen card (Low).** pick.js focuses the group's
  container, so the arrow keys scroll the page instead of choosing, as the select did. Fix:
  `(f.querySelector("input:checked") || f).focus(...)`. The same goes for a click on a group's
  label («Corners:»), which today does nothing: it focuses the checked radio. Put the code
  wherever the caps allow (pick.js first) and test both cases in Chromium: ArrowRight then
  chooses the next card and the preview follows.
- **4961f — Ruling 4863 is built here.** Every earlier-look label names at most two settings
  before «and N more». A style's name, «Feel: …» and a heading count as one each, as today. The
  German 390 px label test covers a label with a style name and one without. The labels pinned
  at three settings change with it (test_earlier_looks, test_preview_shows,
  test_german_round93, test_german_round94 and any other test the fixer finds).
- **4961g — Kept as is.** The Atkinson sample font now loads on every editor visit (+34 KB), and
  the HTML grows by 11.7 KB (1.3 KB gzipped). Both are the price of showing the fonts, and
  viewers get none of it.

## 6. What the fixer decided (Rulings 4962a…)

Built on 4651d2a. Every size and height below was measured on that tree and after the fixes.

- **4962a — «As before» keeps the focus (4961a).** `put` sets `busy`, writes the five, clears it
  and syncs once; `sync` returns while `busy` is set, so the buttons' handlers no longer sync
  themselves. feel.js is **2,197 bytes**; its cap goes to **2,200**, as 4961a allows. The ruling's
  «the next Tab reaches the first card of Corners» cannot hold: the «Feel» row sits right above
  «Try a new look», so the control after «As before» is the «Try a new look» button, and the next
  Tab goes there, whether the focus was kept or fell to `<body>` (Chromium keeps the place in the
  tab order). The Chromium test therefore asserts what tells the two apart: the button is still
  `document.activeElement`, pressed, no `blur` and no `hidden` change on it, and the next Tab
  reaches «Try a new look». A node test pins that a press gives «As before» its end state only.
- **4962b — The own-font card shows while chosen (4961b).** The card's display is `grid`, so the
  rule is `.look-choices .look-choice[hidden]:has(:checked){display:grid}` as ruled. Without
  `:has()` the card stays hidden, as before. Tested with a pasted code: the card shows, checked,
  named «Your own font (none uploaded)»; ArrowRight leaves it for «Same as the text», it hides,
  and ArrowLeft then skips it to «Easy to read».
- **4962c — The cards with a scrollbar (4961c).** The group's column is 280 px with a classic
  scrollbar and 293 px without. A simulation of the wrapping over every card's name, normal and
  bold, in English and German, and the editor itself showed that the ruling's examples each
  still leave a group that wraps into one row more with the bar: a 52 px sample with
  `min-width:60px` the font for headings in English and the buttons in German, a 2 px gap the
  background in English and the buttons in German; most smaller steps then trip on Pattern, whose
  four cards come to between 280 and 293 px. Built: the sample **52 × 26 px**, the card's
  padding **2 px** (1 px beside the chosen card's 2 px border), the radio **11 × 11 px**, the gap
  between cards **2 px** (rows stay 4 px apart), the radio still 3 px from its words. That keeps
  the row count the same from 277.5 to 295.5 px wide whichever card is chosen, in both languages.
  `min-width:64px` becomes `min-width:0`: without a value of its own the card takes the admin's
  `.aligned label{min-width:160px}`. Each card is still **49 px tall** and at least 58 px wide.
  The editor at 1280 × 900 on a migrated copy of r15check.sqlite3 (before = round 93, a9be5a0;
  then 4651d2a; then these fixes):

  | | English, scrollbar | English, none | German, scrollbar | German, none |
  |---|---|---|---|---|
  | Round 93 | 6,798 | 6,728 | 7,325 | 7,292 |
  | 4651d2a | 7,564 (+766) | 7,282 (+554) | 8,039 (+714) | 7,899 (+607) |
  | Fixed | **7,295 (+497)** | **7,207 (+479)** | **7,880 (+555)** | **7,828 (+536)** |

  Rows of cards per group (background … edge) with the bar: 2,2,3,1,1,1,2,2,2 before, **1,2,2,1,1,
  1,1,1,1** after in English (2,2,2,1,1,1,1,1,1 in German), the same as without it. At 390 × 844
  the editor is 11,963 px in English and 12,309 in German (round 93: 11,498 and 11,861). Nothing
  scrolls sideways at 1280, 390 or 320. The Chromium test runs through tidy's visits (a wide visit
  keeps the desktop's bar, `"overlay": true` asks for none; Ruling 5106), in English and German:
  the same rows with and without the bar, every card at least 44 px tall, at most 12 rows.
  choices.css is **6,389 bytes**, under its cap of 6,400, which stays.
- **4962d — The «Feel» help (4961d).** The template's msgid is replaced by the ruled text. The
  German tests of the help are split off and marked as expected to fail until the catalogue has
  it; the other German tests of round 94 still pass. README and the test tour say that only the
  edge needs a coloured header.
- **4962e — The chosen card takes the focus (4961e).** Both halves are in pick.js's editor part,
  sharing one helper, `card(f)`: the group's checked radio, or the field itself. A preview's pick
  focuses it; a click on an element whose next sibling is a `radiogroup` focuses that group's
  chosen card. The admin prints the group's label (no `for`) right before the group, so that is
  the label, and a select's label, the cards and every other element are left alone. No cap had
  room for the label (pick.js 35 bytes spare, appearance-admin.js 44, look-mix.js 15, look-code.js
  10, preview-shows.js 17, compare.js 7, feel.js 3 after 4962a), and the two halves share
  `card`, so pick.js takes both: **3,746 bytes, its cap 3,500 → 3,800** (the size rounded up to the
  next 100), named in test_point_at_the_preview. The node harness learns a group with a chosen
  card; test_preview_shows' preview click now expects the chosen «Cards» card to have the focus.
- **4962f — Two settings in every label (4961f, Ruling 4863).** `most` is 2 for every label; the
  docstring, the comment on `_EARLIER_ORDER`, the «and N more» translators' note, README and the
  test tour say two. Tests that pinned three settings now pin two and the rest: test_earlier_looks,
  test_german_round93, test_choice_cards, test_card_style, test_motion (its look drops the corners
  so the motion is still seen last), test_button_style, test_heading_font, test_own_styles,
  test_picture_cards, test_second_colour and test_german_round16 (which adds a look of two so
  «Immer hell» is still read). The German 390 px test covers a style's name, labels without one,
  and «Wirkung: Verspielt»: two lines each. One case still takes three lines at 390 px: the two
  longest German settings, «Kopfzeile in zweiter Farbe · Hintergrund mit sanftem Leuchten · und 3
  weitere Einstellungen». Two settings is what 4863 rules, so it is pinned at three and left to a
  later ruling.
- **4962g — Words.** One new msgid, «Corners, cards, buttons, the header's edge and pattern in one
  click. Each can still be changed on its own below. The edge shows with a coloured header.»
  (German, written by the main session: «Ecken, Karten, Schaltflächen, Rand der Kopfzeile und
  Muster mit einem Klick. Jede Einstellung lässt sich unten weiterhin einzeln ändern. Der Rand zeigt
  sich bei farbiger Kopfzeile.»). The old help's entry goes stale in the catalogue. The «and N
  more» translators' note changes (two settings); its msgid does not.

## 7. The main session after the fixes (Ruling 4963)

- **4963 — «und N weitere».** In German, the end of an earlier-look label drops the noun:
  «und 2 weitere» rather than «und 2 weitere Einstellungen». The list before it already names
  settings, and every German label gets 14 characters shorter. The English stays «and 2 more
  settings». Measured at 390 px (test_every_german_label_keeps_to_two_lines_at_390_px): the
  label with the two longest German settings, «Kopfzeile in zweiter Farbe · Hintergrund mit
  sanftem Leuchten · und 3 weitere», still takes three lines. It is accepted: the thumbnail
  beside it tells the looks apart, and shortening the settings' own words would change them
  on the look sheet and in «Compare» too.
