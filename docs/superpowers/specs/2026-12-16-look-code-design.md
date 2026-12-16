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
