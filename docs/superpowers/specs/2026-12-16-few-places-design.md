# Polish after round 40: few places left, and row text that wraps well

Status: built. Rulings 580–582. These come from my own look at the home page at 390px
and 1280px with the notice, the spotlight and the more-sessions rows switched on.

- **Ruling 580 — few places left.** The places chip («Noch 3 Plätze frei») turns the
  waiting-list amber when three places or fewer are left.
  - **Why three.** The sign-up form starts at one adult and one child, and a common
    family is two adults and two children. With three places left, such a family no
    longer fits, and a family of three should not wait.
  - **The rule.** The threshold is an absolute number, not a share of the session. Ten
    places left in a session of fifty are plenty for any family.
  - **Where it shows.** The amber appears everywhere the chip does: the home list, the
    picture cards and the spotlight. The session page's own text («Noch 3 Plätze frei»
    above the form) is not a chip and keeps its look.
- **Ruling 581 — the colour adds no meaning of its own.** The number already says how
  few places are left (WCAG 1.4.1), so no word is added and the German stays as it is.
  The chip keeps the people icon. The clock stays with the full session's «Ausgebucht,
  Warteliste offen», so the two amber chips remain distinct without colour. The amber
  pair (`--warn` on `--warn-bg`) is the one the waiting list already uses, and its
  contrast is tested there.
- **Ruling 582 — row text wraps like the paragraphs.** `.session-text` gets
  `text-wrap: pretty`, which the title and the meta lines inherit. A place such as
  «Kirchgemeindehaus, Saal 2» no longer leaves «2» alone on its last line at 390px.
  Paragraphs and the facts list had it already. Browsers without it wrap as before.
  It costs 19 bytes of site.css, now 19920, under the 20200 cap and under
  test_cover_home's 20000.
