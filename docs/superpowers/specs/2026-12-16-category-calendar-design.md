# Round 33: a calendar for one category

Status: spec. Rulings 380–387. No questions were asked; every open point is decided
below as a ruling. Independent of rounds 30–32 (it touches the calendar, the home
page's subscribe card and the README only).

## 1. Why

Round 8 gave families one subscription for the whole club calendar; round 24 gave the
home page a row of categories ("Toddlers", "School children", "Whole family"). A family
with a toddler who subscribes today gets every session, school children's included,
and has to ignore most of them. The filter row already knows what they want: when a
category is chosen, the subscribe card should offer that category's calendar.

## 2. What families see

With a category chosen in the row on the home page, the card **Always up to date** reads:

> **Always up to date**
> Subscribe to the «Toddlers» sessions: new ones and changes appear in your calendar by
> themselves.
> [Subscribe in your calendar app] [Add to Google Calendar]
> Or all sessions: In your calendar app · Google Calendar

With **All** chosen (or no row), the card is exactly as today.

The subscribed calendar is named "<Club> – Toddlers", so a family with two
subscriptions can tell them apart.

## 3. Rulings

- **Ruling 380 — the address.** `calendar.ics?category=<slug>`, the slug the home page
  already uses. Slugs never change (the model says so), so a subscription survives a
  renamed category.
- **Ruling 381 — what it holds.** The same sessions as the club feed (ending at most 60
  days ago, at most 500), keeping those with the category. Cancelled sessions stay,
  marked cancelled, as in the club feed. A session taken out of the category leaves the
  feed, so calendar apps remove it.
- **Ruling 382 — an unknown category.** A slug that names no category (deleted, or typed
  wrong) answers 404, so calendar apps report that the calendar cannot be refreshed and
  keep what they had, rather than silently showing nothing or everything. A category with
  no sessions gives a valid, empty calendar. Any other query parameter is ignored, as
  today.
- **Ruling 383 — the name.** `X-WR-CALNAME` is "<club name> – <category name>" (an en
  dash with spaces), escaped like the club name. The category's current name, so a
  renamed category's calendar is renamed at the next refresh.
- **Ruling 384 — the card.** With a chosen category (also one with no sessions right now),
  the card's sentence names it in «» quotes, its two links are the category's, and a
  second, smaller line offers the whole club calendar's two links. Without a chosen
  category nothing changes, byte for byte. The links use `webcal://` and Google's `cid`
  form like the club links; the category's address is percent-encoded inside Google's.
- **Ruling 385 — caching.** The same `Cache-Control: public, max-age=900` and the same
  dropped `Vary` as the club feed; the query string is part of the address, so caches
  keep the feeds apart.
- **Ruling 386 — the organiser.** Nothing new in the organiser area: sharing the home
  page's link with a category chosen (round 24) already brings families to the card.
  The README says so.
- **Ruling 387 — scope.** The view, the links helper, the card, the README and German. No
  feed of several categories at once, no per-session subscription changes.

## 4. Tests

- Feed: only the category's sessions; cancelled ones marked; the 60-day window; the name
  with an en dash; escaping of a name with a comma or semicolon; an empty category gives a
  valid empty calendar; an unknown or malformed slug gives 404; caching headers equal
  the club feed's.
- Links: the category's webcal and Google addresses (percent-encoded `?` and `=`).
- Card: with a chosen category, its sentence, its links and the second line; with an empty
  chosen category too; without a chosen category byte-for-byte as before; not in the
  editor's preview (the card is hidden there already).
- German: the sentence, the second line.

## 5. Out of scope

- Choosing several categories for one calendar.
- A category calendar link in the organiser area.
