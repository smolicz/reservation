# Round 52: a look to pass on

The organiser's side. A club's look lives in one database. Clubs talk to each other:
the Familienverein in the next village likes the Sonnenberg colours, and a volunteer
trying a new look on a test copy wants it on the real site. Today the only way is to
copy thirteen settings by hand.

This round gives every look a short **look code**, a line of text that can be copied out
of the editor and pasted into another club's editor. Pasting fills the look's fields, the
previews show it, and **Save** keeps it, as with a ready-made style.

## 1. Why

- **Slack does exactly this.** A custom theme is shared as one line of colour values.
  Anyone who receives it can paste it, or apply it with one click. Theme strings for
  Slack circulate on GitHub. The idea is proven: a look that fits in a message travels.
- **It costs the families nothing** and the organiser one field. The code holds only the
  look (`LOOK`): no name, no logo, no text, nothing personal, so it is safe to post
  anywhere.
- **It closes the loop on the club's own styles.**
  - A saved style (round 34) is kept in one club.
  - An earlier look (round 16) is kept in time.
  - A code is kept anywhere text can go: an email, WhatsApp, a sheet of paper.

## 2. Rulings

- **Ruling 860 — the code.**
  - `look1/` followed by the thirteen `LOOK` values in the order of `LOOK`, joined by
    `/`.
  - Colours are written as six lowercase hex digits without `#`. No second colour is
    written as `-`.
  - The other values are the stored choice values (`tinted`, `rounded`, `bold`, …).
    They are the same in every language.
  - Example:
    `look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto`.
  - About 80 characters. It is readable, so a person can see it is harmless and can
    even change a colour by hand.
- **Ruling 861 — reading a code: forgiving with its wrapping, strict with its content.**
  - **Accepted around it:**
    - spaces and line breaks anywhere (removed before reading);
    - quotes and «» around it;
    - upper case;
    - `#` before a colour.
  - **Refused:**
    - a code that does not start with `look1/`;
    - a code that does not have exactly thirteen values after it;
    - a value that is not a colour where one is needed;
    - a choice that this version does not offer.

    One message for all of them: «Diesen Code kann die Website nicht lesen. Bitte den
    ganzen Code einfügen.»
  - A later version that adds a setting writes `look2/…`, and can read `look1/` with the
    new setting at its default. This version refuses `look2/` with the same message.
    Silently dropping settings would make the look differ from the one that was shared.
- **Ruling 862 — the code of a look is computed, never stored.** There is no migration.
  - `look_code(values)` is `values → str`.
  - `read_look_code(text)` is `str → dict`, or raises `ValueError`.
  - Both live in `theming/look_code.py`, next to `normalise_look`. Round trip:
    `read_look_code(look_code(x)) == normalise_look(x)` for every valid look.
- **Ruling 863 — the editor shows the code.**
  - In the «Eigene Vorlagen» section, first: a read-only field «Code dieses
    Erscheinungsbilds» (`look_code`), showing the code of the **saved** look in a
    read-only `<input>`, with a «Kopieren» button. The `<input>` takes the whole width
    and is selected on focus, so a long press or a click selects it all on any device.
  - The help text below: «Mit diesem Code kann ein anderer Verein – oder Sie selbst auf
    einer anderen Website – dieses Erscheinungsbild übernehmen. Er enthält nur Farben
    und Formen, keine Namen und keine Bilder.»
  - Viewers without the change permission see the code too: it is how a committee
    member can pass the look on. For them the section shows with this field alone.
- **Ruling 864 — the code follows the fields.** With JavaScript, the code is recomputed
  whenever a look field changes. That includes a preset, a saved style or an earlier look
  being applied. So the organiser can try a ready-made style and copy its code without
  saving. Under the field, while the fields differ from the saved look, a quiet line
  says «Noch nicht gespeichert.» Without JavaScript, the code is the saved look's.
- **Ruling 865 — «Kopieren».**
  - The button uses `navigator.clipboard.writeText`. On success it says «Kopiert»
    through a polite live region for 3 seconds.
  - Where the clipboard is not available (not a secure context, or refused), the input
    is focused and its text selected, and the live region says «Bitte mit Ctrl+C oder
    lange drücken kopieren.»
  - The button is created by the script, so it is not there without JavaScript.
- **Ruling 866 — pasting a code.**
  - A field «Code einfügen» (`apply_code`, `CharField(required=False, max_length=400)`)
    sits under the code, with the help text «Fügen Sie einen Code ein, um dieses
    Erscheinungsbild zu übernehmen. Gespeichert wird es erst mit «Sichern».»
  - **With JavaScript:** as soon as the field holds a readable code (`input` event), the
    look fields are filled with its values, exactly as a ready-made style fills them.
    This uses the same code path, so the previews, the undo note and the pattern
    previews behave as they do for a style. A polite live region then says
    «Erscheinungsbild übernommen. Mit «Sichern» behalten.» An unreadable code says
    nothing until the field loses focus, then shows the error message under it.
  - **Without JavaScript, and always on the server:** a readable code in `apply_code`
    replaces the posted look fields in `clean()`, before the other look checks. So
    paste-and-save works with no script, and a page whose script filled the fields
    saves the same values.
  - An unreadable code is a form error on `apply_code`, and nothing is saved.
  - After a successful save the field is empty again (it is never pre-filled).
- **Ruling 867 — what a pasted look is.**
  - It is an edit like any other: saving records the previous look as an earlier look
    (round 16), so «Frühere Erscheinungsbilder» can undo it.
  - It does not create a saved style. The organiser can type a name in «Als Vorlage
    speichern» in the same save, as for any look.
- **Ruling 868 — nothing else moves.**
  - The code carries no club name, logo, cover, welcome, notice, contact, links,
    categories, plans or styles.
  - Saving a pasted code changes only the `LOOK` fields.
- **Ruling 869 — script and size.**
  - A new `theming/static/theming/look-code.js`, at most 2000 bytes, loaded only on the
    Appearance editor. It is deferred and has no dependencies.
  - `appearance-admin.js` is **not** changed (its hash is pinned).
  - The code is computed in JavaScript from the same field order the server uses. The
    order is written into the page once as `data-look-fields="accent second_colour …"`
    on the code field, so it cannot drift.
- **Ruling 870 — tests (minimum).**
  - **`look_code` and `read_look_code`:**
    - the round trip for the default look and for a look with every non-default value;
    - each accepted wrapping (spaces, line breaks, quotes, «», upper case, `#`);
    - each refusal (no prefix, `look2/`, twelve values, fourteen values, a bad colour,
      an unknown choice, an empty string).
  - **The editor:**
    - the code of the saved look is shown, to an editor and to a viewer;
    - a POST with a readable code and different look fields saves the code's look;
    - a POST with an unreadable code shows the message on `apply_code` and saves
      nothing;
    - the saved look's earlier look is recorded;
    - nothing outside `LOOK` changes;
    - the field is empty after saving.
  - **The script (in the browser check, not in pytest):**
    - paste fills the fields and the previews;
    - «Kopieren» puts the text on the clipboard;
    - the "not yet saved" line appears and goes.
  - **German:** each new message, red with the old catalogue first.
- **Ruling 871 — the browser check.**
  - Copy the code from the check server's editor.
  - Change the look to a ready-made style and save.
  - Paste the code back and see the fields and previews return, then save.
  - The home page is back to the first look.
  - Axe on the editor section.
  - A phone width (390 px): the code input fits and the button is at least 44 px high.

## 3. Words

| English | German |
|---|---|
| Code of this look | «Code dieses Erscheinungsbilds» |
| With this code another club – or you on another site – can take over this look. It holds only colours and shapes, no names and no pictures. | «Mit diesem Code kann ein anderer Verein – oder Sie selbst auf einer anderen Website – dieses Erscheinungsbild übernehmen. Er enthält nur Farben und Formen, keine Namen und keine Bilder.» |
| Copy | «Kopieren» |
| Copied | «Kopiert» |
| Please copy with Ctrl+C or a long press. | «Bitte mit Ctrl+C oder lange drücken kopieren.» |
| Not saved yet. | «Noch nicht gespeichert.» |
| Paste a code | «Code einfügen» |
| Paste a code to take over its look. It is kept only when you save. | «Fügen Sie einen Code ein, um dieses Erscheinungsbild zu übernehmen. Gespeichert wird es erst mit «Sichern».» |
| Look taken over. Save to keep it. | «Erscheinungsbild übernommen. Mit «Sichern» behalten.» |
| The site cannot read this code. Please paste the whole code. | «Diesen Code kann die Website nicht lesen. Bitte den ganzen Code einfügen.» |

The script's words reach it through `data-` attributes on the field, translated on the
server. The script holds no text of its own.

The main session adds the German after landing and proves it red first.

## 4. The builder check (Rulings 872–879)

A read-only check against the code. Where these rulings differ from §2 and §3, they win.

- **Ruling 872 — the colours and the values, exactly.**
  - A colour in a code is exactly six hex digits, checked with its own pattern.
    `normalize_hex` also accepts three, but a code with `abc` is refused.
  - `look_code(values)` first applies `normalise_look`, so the heading font is written
    `same` when it is the text font's.
  - It returns `""` when any value is not one this version offers or not a colour. A
    stored row can hold such a value (`test_own_styles.py` builds `pattern="stripes"`).
    Then the field shows «–» and no Copy button. A code its own reader would refuse is
    never shown.
- **Ruling 873 — more wrapping is forgiven.** As well as Ruling 861's list:
  - curly quotes “ ” ‘ ’ „ ‚;
  - a trailing `.`, `,` or `;`, as a sentence in an email leaves it;
  - the zero-width characters U+200B and U+FEFF, which messengers insert.
- **Ruling 874 — the script works beside the page's script, not through it.**
  - `appearance-admin.js` binds each style button once at load and fills the fields
    by assigning `.value`, without events. It calls its own `syncPicker()`, `syncNote()`
    and `reloadPreviews()`. There is no undo note in the script, and the pattern note is
    drawn on the server. Ruling 866's "same code path" is therefore impossible without
    changing that script, and it is not changed (Ruling 869).
  - So `look-code.js`:
    - **recomputes** the code on every `input`, `change` and `click` that bubbles to the
      form, in a `setTimeout(0)`, so it runs after the page script's own handlers. That
      covers style buttons, swatches, the pickers and «No second colour», none of which
      fire field events.
    - **fills** the fields from a code by setting each value and dispatching an event:
      - `change` for each select, after checking that the option exists, as the style
        buttons do. Without the option, nothing is filled and the error is shown.
      - `input` for the accent and the second colour, which runs the page script's
        `syncPicker` and its preview reload.

      It never clicks or creates a style button.
  - **For viewers** (no look fields; `appearance-admin.js` stops early) the script only
    adds the Copy button to the static code.
- **Ruling 875 — the field in the admin.**
  - `look_code` is a read-only field of `AppearanceAdmin` (`readonly_fields`), a method
    that **ignores `obj`** and reads `_stored_look()`. After a failed POST, `obj` carries
    the typed values, but the code shown is always the saved look's.
  - It renders `<input type="text" readonly>` with **no `name`**, so nothing is posted
    and the pinned list of posted names holds. Its `data-` attributes are:
    - `data-look-fields`, from `" ".join(LOOK)` in Python, never by hand;
    - the script's words.
  - **Order in «Eigene Vorlagen»:**
    - editors: `look_code`, `apply_code`, `save_style_as`, `remove_styles`, then round
      51's planning fields;
    - viewers: `look_code` alone. The section now shows for them, under the same
      heading.
  - **Pins that change (literals only):**
    - `tests/test_editor_sections.py`: the section lists (56, 70), the viewer lists
      (59–62, 66–71) and the posted-name order (157, `apply_code` before
      `save_style_as`);
    - `tests/test_own_styles.py`: `YOURS`, `YOURS_WITH_TICKS` (321–322), and the
      viewer's last section and its "Your styles" absence (362, 366);
    - `tests/test_reach_the_club.py`: the row order (312) and the viewer's last section
      (294–298).

    If round 51 has changed these lines, its literals are the base.
- **Ruling 876 — a pasted code is applied before the form is cleaned.**
  - Replacing `cleaned_data` in `clean()` leaves three gaps:
    - a bad posted field keeps its error;
    - an omitted second colour keeps the old one;
    - `changed_data` (the "made a little darker" message, the change log) misses the
      change.
  - So `AppearanceForm.__init__`: when the form is bound and `apply_code` is a field,
    read the posted code. If it reads, replace `self.data` with a mutable copy that
    carries the thirteen look values (`second_colour` `""` for `-`).
    `clean_apply_code` raises the one message for an unreadable code and leaves the data
    alone. Every later check, `changed_data`, the change log and a re-shown form then see
    the pasted look.
  - Pasting the code of the look already saved changes nothing and records no earlier
    look, as for any save without a change.
- **Ruling 877 — the club's words.** §3 is corrected:
  - Django's Save button is «Speichern» in this project (the catalogue overrides
    «Sichern»). The apply help ends «… erst mit «Speichern».», and the live region says
    «Erscheinungsbild übernommen. Mit «Speichern» behalten.».
  - "Copy" and "Copied" already exist («Kopieren», «Kopiert»): reused, no new msgid.
  - The fallback reuses "Select the text and copy it" («Bitte markieren Sie den Text und
    kopieren Sie ihn»), used by the share panel, instead of a new sentence.
  - The earlier looks are called «Zuletzt verwendet» in the editor. Ruling 867 refers to
    them by that name.
  - "Save as a style" is «Dieses Erscheinungsbild als Vorlage speichern» in the editor.
    Ruling 867 refers to it by that name.
- **Ruling 878 — the script's size and its tag.**
  - The cap is **3500 bytes**. 2000 is not enough to build, parse, check options, fill,
    copy and announce.
  - It is loaded in `change_form.html`'s `extrahead` with `defer`.
  - Its tag must not contain the text `appearance-admin.js`: three tests pick the first
    tag that does.
  - It looks up fields by name (`form.elements[name]`), never by the page script's
    order.
- **Ruling 879 — when the script fills.**
  - On `paste` (after the paste lands, in a `setTimeout(0)`) and on `change`.
  - On `input` only when the whole text reads, so typing a code by hand fills nothing
    until it is complete.
  - «Noch nicht gespeichert.» is drawn by the script, for editors only.
  - The server's `max_length=400` counts the raw text, which leaves room for any wrapping.

## 5. What was built (Rulings 887–889, 896–899)

Rulings 892–895 were taken on the main branch while this round was built, so the
build's four last rulings are numbered 896–899 here.

- **Where it is:**
  - `theming/look_code.py` writes and reads the code (`look_code`, `read_look_code`).
  - `AppearanceForm` has `apply_code`, and `AppearanceAdmin` has the read-only
    `look_code`, first under «Eigene Vorlagen».
  - `theming/static/theming/look-code.js` is 3389 of 3500 bytes. Its `make()` and
    `parse()` are run in node by pytest against the Python.
- **The browser check (Ruling 871)** passed on the check server at 1280 and 390 px:
  - «Kopieren» put the code on the clipboard and the live region said «Kopiert» for 3 s.
  - A ready-made style changed the code and showed «Not saved yet.»; saving it changed
    the home page.
  - Pasting the first code (a real paste) filled the fields, reloaded the three
    previews and said «Look taken over. Save to keep it.». Saved, the home page was
    the first look again.
  - Half a code filled nothing and said the error on blur, in the error colour.
    Posted, an unreadable code («Hello») got the same message from the server, and
    nothing was saved.
  - Axe found nothing in the section (fresh, with either error, at 390 px, for a
    viewer).
  - At 390 px the input fits (it scrolls inside), the button is 44 px high, and the
    page does not scroll sideways.
  - A viewer sees the code and can copy it. Without a clipboard, the code is selected
    and the live region asks to copy it.
- **Ruling 887 — two more pinned tests change.** As well as Ruling 875's list, these
  changed their literals only, because the section now shows for viewers:
  - in `tests/test_editor_sections.py`, the viewer's headings gain «Your styles» and
    the viewer has 8 fieldsets instead of 7;
  - in `tests/test_look_for_a_season.py`, the editor's lists start with `look_code`,
    `apply_code`, and the viewer's planning check expects `[["look_code"]]`.
- **Ruling 888 — a colour being typed.** While a colour is not six digits (half typed,
  or three digits), the script shows «–» and disables «Kopieren». The server saves six
  digits, and the code follows.
- **Ruling 889 — the live regions come from the server.** Both are in the page from the
  start, so screen readers follow them:
  - an empty `role="status"` span in the code's row;
  - another after the paste box, from a small widget (`PasteCodeInput`).
- **Ruling 896 — the script fills on `input` only (refines Ruling 879).** A paste fires
  `input` once it has landed, and `change` brings nothing that `input` has not seen. A
  readable code fills again each time the box is edited, which changes nothing.
- **Ruling 897 — the error's colour.** `aria-invalid` on the paste box gives the note
  the error colour. It is set on blur for an unreadable code, and cleared once a code
  reads.
- **Ruling 898 — «same» is written, not read.** The script's `parse()` leaves a heading
  font that equals the text font as it is. `make()`, `look_code()` and
  `read_look_code()` write or read it as `same`.
- **Ruling 899 — the 400 characters.** Django checks `max_length` on the text after
  stripping. The form takes over a pasted look only when that same text is at most 400
  characters, so a code the field refuses never reaches the look fields.
