# Round 25: picture cards on the home page — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

The home page is one narrow column of session rows with a small square
picture at the side. That is right for finding a date, and it is what most
clubs want. But a club with good pictures (a forest day, a lantern walk, a
toddler gym) shows them as 112 px thumbnails, and on a laptop two thirds of
the screen stay empty. Clubs that care about their look ask for "bigger
pictures, like event sites".

Research:
- Lists suit scanning and comparing (dates, times, places); cards suit
  visual, exploratory browsing and grouping
  ([Nielsen Norman Group: Card View vs. List View](https://www.nngroup.com/videos/card-view-vs-list-view/);
  [Webdesigner Depot: Cards vs. lists, how they impact UX](https://www.webdesignerdepot.com/2017/01/cards-vs-lists-how-they-impact-ux/)).
  So the list stays the default and cards are the club's choice.
- Grid auto-placement must not take items out of source order (no `dense`
  packing), so keyboard and screen reader order match what is seen
  ([MDN: Grid layout and accessibility](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Grid_Layout/CSS_Grid_Layout_and_Accessibility)).
  Moving a decorative picture visually above a card's title does not change
  its meaning
  ([WebAIM: Flexbox and the screen reader experience](https://webaim.org/blog/flexbox-and-the-screen-reader-experience/)).

## 2. What families see

With **Picture cards** chosen, each coming session is a card with its
picture large on top, the date tile overlapping the picture's lower left
corner, and title, time, place and chips below. On a phone the cards stack
in one column; on wider screens two, at most three, sit side by side under
the same month headings. A session without a picture gets a quiet panel in
the club's tone instead, with the header pattern if the club chose one, so
the grid stays even.

## 3. Rulings

- **Ruling 239 — the choice.** `Appearance.layout`: **List** (default, as
  today) or **Picture cards**. On the Appearance page after Pattern, with
  help text: "Picture cards show each session's picture large, in up to
  three columns on wide screens. Best when most sessions have a picture."
  Part of the look (`LOOK`), so earlier looks keep it and the first-steps
  look step counts it. The live preview follows it.
- **Ruling 240 — the grid.** Only the home page's session lists change. A
  card grid with `repeat(auto-fill, minmax(min(100%, 17rem), 1fr))`, no
  dense packing, the same DOM order as the list. Month headings span the
  grid. The home page's content area widens in this layout (about 64rem
  wide at most) so two or three cards fit; the welcome card, the
  "Always up to date" card and headings keep a readable line length. The
  header band's inner width follows the page's content width so the club
  name lines up with the content below.
- **Ruling 241 — the picture.** The picture fills the card's top at one
  fixed ratio (3:2) with `object-fit: cover` and the saved focus. It uses the
  small rendition (640 px) with the large one in `srcset` and `sizes` that
  match the grid, lazy loaded except the first row. Its view transition to
  the session page stays.
- **Ruling 242 — without a picture.** The same 3:2 area as a calm panel:
  the accent blended lightly into the card background (both schemes), with
  the header pattern's tile when the club chose one. Decorative only
  (`aria-hidden`).
- **Ruling 243 — the date tile.** It sits over the lower left of the
  picture area, half on the picture and half on the card, with a ring in
  the card's background colour so it reads on any picture.
- **Ruling 244 — everything else stays.** The session page, emails,
  posters, share pictures, link cards, the programme and the calendar feed
  are unchanged. Dark mode, every corner style, both header styles and the
  pattern work in both layouts. Category labels (round 24) sit in the card
  text as in the list.
- **Ruling 245 — cost.** No new queries: the list already loads the picture
  facts. No new image sizes.

## 4. Translations (German)

| English | German |
|---|---|
| Layout of the home page | Darstellung der Startseite |
| List | Liste |
| Picture cards | Bildkarten |
| help text | Bildkarten zeigen das Bild jedes Anlasses gross, auf breiten Bildschirmen in bis zu drei Spalten. Am besten, wenn die meisten Anlässe ein Bild haben. |
| List / Picture cards (earlier look labels) | Als Liste / Als Bildkarten |

## 5. Tests (high level)

- Model default, choices, migration; part of `LOOK`; earlier looks keep and
  label it; the first-steps look step counts it.
- Home page: the list markup unchanged by default; with cards, the grid
  class, pictures with srcset/sizes and focus, panels for sessions without a
  picture (aria-hidden), month headings, the same order of sessions.
- The preview follows an unsaved layout and ignores an invalid one.
- Session page, emails and poster unchanged.
- Browser (controller): screenshots at 375, 900 and 1440 px, light and dark,
  both header styles, with and without pictures and pattern; axe.

## 6. Out of scope

A layout per month or per category; a family-side switch between list and
cards; a featured (larger) first card; masonry layouts.
