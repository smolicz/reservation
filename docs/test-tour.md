# A guided tour to test the app

About 45 minutes. Each step says what to do and what should happen. If something
behaves differently, note the step number.

The pages follow your browser's language (German or English). To follow this tour with
English labels, choose **English** at the bottom of any member page; the organiser area
follows the same choice.

## 0. Start it

With Docker (see **Try it on your computer** in the README):

```sh
docker build -t reservation .
docker run --rm --name reservation -p 8000:8000 \
  -e SECRET_KEY=try-it-out -e SITE_URL=http://localhost:8000 reservation
# in a second terminal:
docker exec -it reservation python manage.py createsuperuser
docker exec -it reservation python manage.py demo
```

Without Docker (Python 3.12):

```sh
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
DEBUG=1 python manage.py migrate
DEBUG=1 python manage.py createsuperuser
DEBUG=1 python manage.py demo
DEBUG=1 python manage.py runserver
```

Emails are not sent: they appear in the terminal where the server runs.

To try it on your phone as well, use your computer's address in the same Wi-Fi (for
example `192.168.1.20`) in `SITE_URL`, so that the links in emails and QR codes lead
there: with Docker, `-e SITE_URL=http://192.168.1.20:8000`; without Docker,
`SITE_URL=http://192.168.1.20:8000 DEBUG=1 python manage.py runserver 0.0.0.0:8000`.
Then open that address on the phone.

## 1. The organiser's first look

1. Open <http://localhost:8000/admin/> and log in.
   **Expect:** a start page with **First steps** (club name, look, first session,
   remove examples) and **Coming up** with the example sessions, how full each is, and
   links to Share, Poster, Attendance list and Copy.
2. Click **Year in numbers**.
   **Expect:** sessions held, families, children and adults, a small chart per month, the
   best attended sessions; **Print** gives a clean page. Example sessions are never
   counted, so while there are only examples every figure is 0 and the list is empty:
   come back after section 5.

## 2. Design the club's look

Open **Website → Appearance**. The page is in sections (**Your club**, **Notice**,
**Colours**, **Letters**, **Shapes and header**, **Home page**, **Cover picture**,
**Contact**, **Your styles**). The previews follow every change at once: wherever
there is room, on most laptops too, they stay beside the form as you scroll; folding
the admin menu away (**«**) gives more room. On a narrower screen they are below the
form, and **See the previews** at the top jumps there.

1. Type a club name and save.
   **Expect:** the first step is ticked off on the start page, and so is the second,
   «Make it look like your club»: the look is on the same page, and saving it as it is
   counts as choosing it.
2. Click each **ready-made style** in turn.
   **Expect:** colours, letters, corners and header change in the previews; nothing is
   saved until you press Save. Before you click, each button shows a small picture of
   its style: the page, the header band, a card with «Aa» in its heading font, and its
   colours; Slate's «Aa» has serifs, Berry's is rounded.
3. Type your own club colour (for example `#1f6f5c`) or use the colour picker. Try a
   very light one (`#ffe066`).
   **Expect:** text stays readable; a very light colour gets a darker outline on buttons.
4. Upload a logo (PNG, JPEG or WebP, up to 300 KB).
   **Expect:** its main colours appear under **From your logo**; one click uses one.
   If the logo already holds the club's name, tick **Logo only in the header**.
   **Expect:** the previews show the logo larger, without the name beside it.
5. **Second colour:** click a suggestion.
   **Expect:** the date of each session and the chosen category take it; buttons stay in
   the club colour.
   Then **Background:** choose **Soft glow**.
   **Expect:** in both home previews two faint glows come from the top corners, the club
   colour on the left and the second colour on the right; the boxes, the header and the
   notice stay solid, and all text stays readable, in light and dark mode.
   Then **Paper**: the page gets a fine grain like drawing paper (darker specks on a light
   page, lighter ones on a dark page); the cards stay smooth. Printed, the grain is gone.
6. **Font** and **Font for headings:** choose Modern text and Classic headings.
   **Expect:** the club name, page titles and session names change; the rest does not.
   Then **Headings** (after **Font for headings**): choose **Large**, then **Capitals**.
   **Expect:** in both previews the page titles, section headings and session names grow
   and get heavier, then turn to capitals with a little space between the letters (with
   Capitals the club name too); the dates and the small **Other dates** label stay as they
   are. Save Capitals, give a session a long title such as «Familien-Spielnachmittag in der
   Turnhalle Schulstraße» and open it on a phone (or a window 320 px wide): the title wraps,
   no word is cut, nothing runs off the side, and «ß» shows as «SS». A ready-made style and
   **Try a new look** keep your choice; printed, the headings are as before.
   Then **Your own font** (after **Font for headings**): upload one of the app's own files,
   `theming/static/theming/fonts/literata-latin-wght-normal.woff2`, and save.
   **Expect:** **Font for headings** shows **Your own font**, **Current font** names «Literata»
   with a line in it, and the previews' club name, page titles and session names change while
   the text does not. A picture renamed to `.woff2` or a file over 400 KB is refused with a
   plain message. Tick **Remove your own font** and save.
   **Expect:** the headings are in the text's font again (**Same as the text**), and **Your
   own font** is no longer offered until a file is uploaded.
7. **Header pattern** (dots, waves, confetti) and **Layout of the home page** (list or
   picture cards).
   **Expect:** the home preview changes; the pattern sits at the right end of the band.
   Choose **Club colour** under **Header**, then **Edge of the header**: **Curve**, **Slant**
   and **Wave**.
   **Expect:** the band's lower edge takes the shape in every preview, and a notice or a
   cover right under it tucks in beneath the shape. With a **Light** header the edge stays
   straight, whatever is chosen (the help says so). Printing shows a straight band.
   Then choose **Second colour** under **Header** (a second colour chosen in step 5).
   **Expect:** the band, its pattern and its edge take the second colour, the club name in
   white or dark letters, whichever reads better; in dark mode a deep shade of it (a light
   yellow or orange stays light, with dark letters); buttons and links keep the club colour;
   on an Android phone the browser bar takes the band's colour. Click **No second colour**.
   **Expect:** «Choose a second colour first.» shows under **Header**, and the previews show
   the band in the club colour; type a second colour and the note goes and the band comes
   back. Saved without one, the choice is kept and the pages show the club colour.
   Then **Cards** (after **Corners**): try **Outlined**, then **Bold**.
   **Expect:** every box in both previews (the welcome, each session, the spotlight, the
   sign-up form) gets a thin line, then a thick outline in the text colour with a solid shadow in the
   club colour. A ready-made style keeps your choice.
   Then **Buttons** (after **Cards**): try **Tinted**, **Outlined** and **Bold**.
   **Expect:** the sign-up button in the session preview and the spotlight's button in the
   home preview take a light shade of the club colour with deeper words, then a line in the
   club colour, then a thick line in the text colour with a solid shadow; in the dark
   preview too, always readable. Save **Outlined** and open a session page on a phone: the
   bar at the bottom is filled in the club colour, as with **Filled**, and with a keyboard
   its focus ring shows. With **Outlined**, on the page the confirmation link opens,
   **Change or deregister** has a thinner line than **Add to calendar** above it. A
   ready-made style keeps your choice, and **Try a new look** gives bold buttons only with
   bold cards. Printed, the buttons show as before: only the forms, the phone's bar and the
   spotlight's button are left out.
   Then **Motion when scrolling** (after **Buttons**): choose **Rise** and save; the
   previews stay still, so open the real home page on a phone and scroll.
   **Expect:** each session fades in and rises a little as it comes into view; with the
   phone's reduce-motion setting on, nothing moves.
8. **Text size:** choose Larger.
   **Expect:** all text in both previews grows by about an eighth; nothing runs off the
   side. The organiser area, emails and the printable programme keep their size.
9. **Dark mode:** follow the device, always light or always dark.
   **Expect:** with **Always dark**, every page the families see is dark on every
   device, and both previews show the dark page; the light one is headed «Light mode: shows the dark page». Printing any page
   (Ctrl+P) gives dark text on white paper in every mode.
   With **Always dark**, choose a navy club colour such as `#1b2a5e` and **Club colour**
   under **Header**, then a yellow one such as `#f2c400`.
   **Expect:** in the dark preview the navy club's links and buttons stay blue instead
   of greying out; the yellow club's band stays yellow with dark letters, and its
   links and buttons stay yellow. All text stays readable.
10. Save, change something else, save again; then look under **Recently used**.
    **Expect:** your earlier look is listed with what it does differently from the saved
    look, at most two settings (after a ready-made style's name too) and «and 1 more
    setting» (or more) after them, or its colour when only the colour differs; one click
    brings it back into the form.
    Type a name under **Save this look as a style** (for example «Sommer») and save.
    **Expect:** it appears under **Your styles** at the top; one click brings the whole
    look back, and up to six can be kept.
11. Add a **cover picture** and choose its focus.
    **Expect:** it shows across the top of the home page.
12. Under **Cover picture**, choose **Large picture** under **How the picture sits** and save;
    then **Beside the welcome text**.
    **Expect:** the previews follow each choice at once. Large: on the home page the picture
    is taller, the welcome card rests on its lower edge, and on a phone held upright the
    heading **Upcoming sessions** is still in view; on a laptop (1280 × 800) the picture
    takes half the window and the first session's card starts in the first screen. Beside: on a computer the picture sits
    beside the welcome text in one card; on a phone (and in the narrow preview) it is the
    card's picture above the text. With neither welcome text nor logo it is the band.
    With a headline and two lines of text the picture reaches the card's lower edge. Paste a
    long welcome text (several paragraphs): on a computer the picture grows only until it is
    a little taller than wide (4 : 5), stays at the top of the card, and the text runs on
    beside it, past the picture's lower edge, never a thin stretched strip. Printing shows no picture in any of the three.
    Then, under **Colours of the picture**, choose **Soft tint**: the picture takes on a
    breath of the club colour. **Club colours**: its darks become a deep shade of
    the club colour and its lights a pale one, like a two-tone poster. Try it with a dark
    look too. A link shared in a chat still shows the photo as it was taken.
    Then, with a welcome text of two lines, choose **First line as a headline** under
    **Style of the welcome text** (in **Your club**): in each of the three ways, and without
    a picture, the first line shows large in the font for headings, the rest below it.
13. Under **Contact**, type a club email address and a link to your website or
    Instagram page, and save.
    **Expect:** the foot of every page shows the address and the link by name
    («Instagram»); the session page has «Questions? Write to the club» under the sign-up form; a reply to
    any of the club's emails goes to that address.
14. Under **Notice**, type a short line (for example «Sommerpause bis 12. August»), pick
    a day a few days ahead under **Show until**, and save.
    **Expect:** every page the families see shows the line in a band under the header,
    also on a phone. After that day it disappears by itself, and the editor says the
    notice has ended. Empty the line to take it away at once.
15. With a style saved (step 10), choose it under **Plan for a while**, pick today under
    **from** and tomorrow under **until**, and save.
    **Expect:** «Plan … saved.»; a note at the top of the editor says until when the site
    shows the style, while the editor's previews keep the club's own look. The home page
    and a session page wear the style, the club's name and notice unchanged. Tick the
    plan under **Remove plans** and save: the home page is the club's own again.
16. Under **Your styles**, click **Copy** next to **Code of this look**; then click a
    ready-made style and save.
    **Expect:** «Copied»; while the style is not saved, «Not saved yet.» shows under the
    code, and after saving the code is the style's. Paste the copied code into **Paste a
    code**.
    **Expect:** the fields and the previews go back to the first look at once, with
    «Look taken over. Save to keep it.»; save, and the home page has its first look
    again. Paste only half a code and leave the field: «The site cannot read this code.
    Please paste the whole code.», and nothing changes.
17. Under **Home page**, tick **Show a month overview** and save; open the home page on a
    phone.
    **Expect:** the home preview shows it at once. Above the list, a calendar for each
    month with sessions (Monday first): today has a ring, the days before it are grey,
    and a day with sessions has a coloured dot for each, at most three. Tap a day: the
    page jumps to its first session, outlined and fully shown, also with **Rise**.
    Choose a category: only its days stay marked. Print the page: no calendar.
    With sessions in two or three months, the months sit in a row on a phone: one fills
    the card, the edge of the next peeks in, and you swipe from one to the next. The two
    arrows above the row do the same, and each greys out at its end. On a wide screen
    with **Picture cards**, the months stand side by side as before.
    Then, with **Picture cards**, choose **Club colours** under **Colours of the session
    pictures** (the last field of **Home page**).
    **Expect:** the home preview's pictures turn into two-tone pictures in the club's
    colours at once, the example sessions' too; save, and on the home page the cards, the
    spotlight and a session's large picture all wear them, also in dark mode (a little
    dimmer). A link shared in a chat and a printed page still show the photos as taken.
18. Change the club colour without saving, then click **See it on a phone** under the
    code.
    **Expect:** a new tab with a QR code, the end two days from now, and the link. Scan
    the code with a phone (on the same network, with `SITE_URL` set to the computer's
    address).
    **Expect:** the home page in the new colour, under a dark band «Preview of a look
    that is not saved. Only in this browser, until …» with **End preview**; a session
    page wears it too. On the computer the home page keeps the saved colour. Tap **End
    preview**: the phone shows the saved look again.
19. Under the ready-made styles (after **Feel**), press **Try a new look** a few
    times.
    **Expect:** each press puts a new mix of colours, fonts, corners, cards, header and
    pattern into the fields and the previews, with «A new look is in the previews. Save
    to keep it.»; text size, dark mode, motion and the home page stay. Tick **Colours**
    under **Keep** and press again: the colours stay; **Colours from the logo**, if it
    shows, is dimmed. Untick **Colours**. With a saved logo in colour, **Colours from the
    logo** is ticked and each press takes the club colour from the logo's swatches; tick
    **Remove logo** and the tick goes, untick it and the tick is back. Tick all three: the button looks
    dimmed and a press says «Nothing left to mix: untick a box.». Untick them and press
    **Back** until it is dimmed: the saved look is back and «Not saved yet.» is gone.
    Press **Try a new look** once more, open the home page in the same tab with **View
    site** at the top (the editor's own home page link opens a new tab), then come back
    with the browser's **Back** button.
    **Expect:** wherever the browser kept the fields' new values, the previews and «Not
    saved yet.» follow them.
20. Point at the header in the light home preview, then click it.
    **Expect:** a dashed outline with «Header» round it; the page jumps to **Header**,
    which has the focus and is outlined for two seconds.
    Then, with sessions coming up, click the **Outlined** card under **Buttons** (under
    **Shapes and header**); press Tab on to **Motion** and choose **Rise**.
    **Expect:** both page previews scroll to the session's button and ring it for two
    seconds, and after the reload they show it again, outlined; the email preview,
    the page and the preview column stay where they are. Choosing **Rise** keeps the
    previews where they were. Choose **Large picture** under **How the picture sits** while
    **Show** is on **Session page**: the switch goes to **Home page** once and the previews
    show the picture. Click a ready-made style that changes more than two settings: the
    previews start at the top. Empty **Notice**: the previews stay where they are and the
    switch does not move.
21. Type another club colour without saving, then press **Show the saved look**, beside
    **Show** above the previews.
    **Expect:** the button appears once the previews change; pressed, the three previews show
    the saved colour, with «The previews show the saved look. Press again to see your
    changes.» under it, and the colour box keeps your colour. Press again: your colour is
    back and the line is gone. Press once more, then type in **Club name**: the button is no
    longer pressed and the previews show the new name. A cover picture chosen but not saved
    stays in the page previews while you compare (a known limit).
22. At the top of the editor, above the ready-made styles, look at **Tips for your page**.
    **Expect:** with the demo and no contact address yet (before step 13), one tip: «Families
    cannot write to the club: there is no contact address. …» and **Email for questions**;
    the click lands on that field with its label in view. Then save a few causes: **Picture
    cards** with the picture removed from half of the cards (dates of a kind share one), a logo under 144
    pixels high with a welcome text (112 with **Logo only in the header**, 96 with neither a welcome
    card nor the tick), a cover picture under 1200 pixels wide across
    the top, a second colour almost the club colour (`#2a6f4e` with `#2e7553`), a welcome text
    over 400 characters, a notice whose **Show until** has passed.
    **Expect:** one sentence each, in that order, under «About the saved look.», each with its
    links (the cards' tip also with **Sessions**). Nothing stops a save, and an unsaved change
    does not change the box. Remove a cause and save: its tip goes, and with the last one the
    box. On a laptop the previews stay beside the form. Someone who may only view the
    appearance sees no box. Then save **Second colour** under **Header** with the second
    colour `#fff3b0`.
    **Expect:** the close-colour tip gives way to «The header in the second colour hardly
    stands out from the page. …» with **Second colour (optional)** and **Header**; with
    `#f2b705` it goes.
23. Print the look on one sheet: at the top of the editor, **Look on one sheet** (beside
    **History**).
    **Expect:** a new tab with the saved look on a sheet of paper: the colours with HEX and
    RGB, the contrast table, the fonts, the logo on its backgrounds and the shapes; a colour
    you changed in the editor without saving is not on it. **Copy** under a colour puts its
    code on the clipboard and says «Copied». **Print** (or the browser's print preview,
    A4): one page, with the colours printed, no toolbar and no **Copy** buttons. With a
    yellow club colour such as `#f2c400` saved, the links swatch says it is made darker,
    and white on the club colour reads «1.6 ✗ too weak». In German the numbers have a
    comma («4,5»).
24. Look at the choices under **Colours**, **Letters** and **Shapes and header**.
    **Expect:** **Background**, **Font**, **Font for headings**, **Headings**, **Corners**,
    **Cards**, **Buttons**, **Pattern** and **Edge of the header** are cards, a few to a
    row, each with a small picture in the saved colours: the page and a card for each
    background, «Aa» in each font (**Same as the text** in the font chosen above it, and it
    follows when you click another), corners and cards in their shapes, a button in each
    style, the header band with each pattern and edge. The chosen card has a dark border
    and bold words. Click **Round** under **Corners**: the cards and buttons in their
    pictures take round corners and the previews follow. Then press Tab from **Text size**:
    the focus is on the chosen corners card with a ring; the arrow keys choose the next
    card (and the previews follow), Tab goes on to **Cards**. Press Enter on a card: nothing
    is saved. Click the words **Corners:**, or the cards in a preview: the chosen card has
    the focus and the arrow keys choose. Without a font of your own, **Font for headings**
    shows no card for it, unless a pasted code chooses it: then its card shows, chosen, until
    you choose another. On a
    phone the cards wrap and nothing scrolls sideways. In Windows' high contrast (forced
    colours) the chosen card has the system's highlight border. Someone who may only view
    the appearance sees the choices as words.
25. Under **Recently used** (or the ready-made styles), look at **Feel**.
    **Expect:** **Calm**, **Friendly**, **Playful** and **Sporty**, each with a picture of
    the saved look in its shapes, and a line of help; the one the form is in shows pressed.
    Press **Playful**: **Corners**, **Cards**, **Buttons**, **Pattern** and **Edge of the
    header** change to round, bold, bold, confetti and wave (the edge shows in the previews
    with a coloured header), the colours and letters stay, the previews start at
    the top, **Playful** shows pressed and **As before** appears. Press **Sporty**, then
    **As before** with Enter: your own five shapes are back, **As before** shows pressed and
    keeps the focus (Tab goes on to **Try a new look**). Press
    **Playful**, then a ready-made style: no feel shows pressed. Press **Playful**, tick
    **Shapes and header** under **Keep** and press **Try a new look**: the shapes stay and
    **Playful** stays pressed. Save with **Playful**, then change a shape and save again:
    under **Recently used** the earlier look says «Feel: Playful».

## 3. Sessions

1. **Sessions → Add**: title, place, start and end, a fee, a maximum of 4 people, a
   picture, and two categories (type a new one under **New category**). Pick the start's
   date and a time of 23:00 with the device's own pickers, then tap **2 h** under **Duration:**.
   **Expect:** under **When**, «All times are local time in Zurich.»; the end's date follows
   the start's, and after the tap the end is 01:00 the next day, said under the buttons.
   The session appears on the home page with its picture and its
   categories; with two categories in use, a filter row appears on the home page.
2. Try an end before the start.
   **Expect:** "The end must be after the start."
3. Open the session again and look at **Share**.
   **Expect:** the link, a WhatsApp message (**Open in WhatsApp**), a **Poster (A4)** with
   a QR code, and a **Share picture** (1080 × 1350). At the top, a card gives the day, time,
   place and how full it is, with **Write to the families**, **Share**, **Poster** and
   **Attendance list**; the form is under **What and where**, **When**, **Places and fee**
   and **Picture**, and the title box shows a long title whole.
4. **Copy session** at the top.
   **Expect:** a new form filled in, one week later; nothing is saved until you save.
5. **Repeat** beside it. Keep **Every week**, tap **Show the dates**, untick two dates,
   then **Make**.
   **Expect:** the proposed **Until** is twelve weeks on, and twelve dates are listed, all
   ticked; the button follows the ticks («Make 10 sessions»). After **Make**, the sessions
   list, which starts with the coming sessions, soonest first, then the past ones, shows the
   ten new sessions and «10 sessions made, from … to ….»; its category filter ends with
   **No category** («Ohne Kategorie»). The start page's recent actions list them.
   **Repeat** again and **Show the dates**: the ten made dates are greyed out, «(already
   there)», and cannot be ticked. A day more than a year on under **Until**: «Up to one
   year after the session.»
6. Open the home page.
   **Expect:** the session and the dates **Repeat** made are one card; under it «More
   dates» and a chip for each further date with its places left, three at most; with more,
   the first two and then «All 11 dates», which opens the card's page at **Other dates**
   with every date shown. No chip names the year unless the date is a year or more away.
   On a phone (390 px wide) the list is one compact row per session: the date beside the
   title, the time, place and chips below, no picture; the series' three chips fit on one
   line. A wide window shows the pictures again. A month with no card
   left has no heading of its own. On a date's page, **Other dates** comes after the
   description, above the places, and **More sessions** at the end leaves that afternoon out.
   With more than four further dates (make a weekly series up to a year ahead), a date's
   page shows the next four chips in one row (three on a tablet, two on a phone, one on a
   very narrow one), with **All N dates** (N depends on today's date, about 51) at the row's
   end, as a chip of up to two lines; open it: in place of the row, every further date,
   each a chip, in date order. Printed, the home page shows no chips.
7. **Print programme** (on the start page).
   **Expect:** an A4 page with the coming sessions grouped by month and a QR code.
8. **Categories**: open one and pick a **Colour** (for example Sky blue), then another
   with a different colour.
   **Expect:** the list of categories shows each colour; on the home page, the session
   page and the filter row a small dot in that colour stands before the category's
   name. The name always stays, so the colour is never the only sign.
   Pick a **Sign** for one of them (for example Pram). **Expect:** on the home page its
   picture stands before the name, in a disc of its colour; the list shows it under **Sign**.
9. The example «Laternen basteln» is in the spotlight already: open it and untick **Show
   in the spotlight** first. Then open a session a few weeks ahead and tick it there.
   **Expect:** the home page shows it large under the heading, «Not to be missed», with
   its picture, date, place and a **Sign up** button, and still in its month below.
   Tick the very next session instead: it moves up into the spotlight and is not shown
   twice. A family who chose a category sees the spotlight only if it is in it.
10. Choose **Deutsch** at the bottom of a member page, then open a session in the
   organiser area.
   **Expect:** all three buttons at the bottom say «Speichern» («Speichern»,
   «Speichern und neu hinzufügen», «Speichern und weiter bearbeiten»), the tool at the
   top that lists the changes is «Verlauf», and the sidebar's section is «Programm».
   Nowhere «Sichern», «Geschichte» or «ß». Switch back to **English** to go on.

## 4. As a family (best on a phone)

1. Open the home page.
   **Expect:** the club's look, the coming sessions, the category filter, and a card
   **Always up to date** for subscribing to the calendar.
   Choose a category in the filter row.
   **Expect:** only its sessions, and the card now offers that category's calendar,
   with a smaller line for the whole club calendar.
2. On a phone, open a session that takes sign-ups and scroll slowly down.
   **Expect:** a **Sign up · … places left** bar (**Join the waiting list** when full)
   fixed at the bottom of the screen, within the page's column; the page has no empty band
   above the form, and the bar takes no room of its own. As soon as the top of the form
   comes into view the bar disappears, nothing moves, and it comes back when you scroll up
   until the form is out of view again. Scrolled on past the form to the page's end, it
   stays away, also after a jump straight to the end. Tapping the bar jumps to the form. There is no bar on a wide screen, nor on a session that is
   cancelled or has taken place. In the home list a session with a fee shows it under
   the place.
   On a computer (a window 960 px wide or more), the same page has two columns: the
   picture, title, details, description, other dates and **More sessions** on the left,
   the sign-up form (or the waiting list) on the right, which stays in view while you
   scroll; a form taller than the window scrolls inside its card. A cancelled or past
   session keeps one column. The club's name in the header starts at the same place on
   the home page, a session page, **My sign-ups** and every other page.
3. Open your new session and sign up with a mistyped address such as
   `anna@gmial.com`.
   **Expect:** "Did you mean anna@gmail.com?"; one tap corrects it.
4. Leave the name empty and tap **Sign up**.
   **Expect:** the page comes back at the form with «Please check your details» at its
   top, focused, and the tab title starts with «Error:» (on a computer too, where the
   form stands beside the details). Its link «Please enter your name.» moves you to the
   name field.
5. Sign up for real.
   **Expect:** the next page names the address the email went to. The email is in the
   server's terminal; open its confirmation link.
   **Expect:** «You are signed up»: the green circle settles in, the tick draws itself and
   a few pieces of confetti in the club's colours fly out from behind the circle and fade,
   once, in about a second; the heading and the buttons are there at once. Open the link
   again within ten minutes: the same. Eleven minutes later, with the device set to reduce
   motion, or with **A small celebration when a sign-up is confirmed** (under **Shapes and
   header**, after **Motion when scrolling**) unticked, the page is still.
6. Use the link in the email to change the number of people.
   **Expect:** «Saved: …» with the new numbers at the top of the page.
   Then tap **Deregister**.
   **Expect:** the question «Deregister from “…”?», focused, saying what happens to
   your places. **Keep my sign-up** changes nothing; **Yes, deregister** deregisters.
7. Open **Eltern-Kind-Turnen**, which asks «Allergien oder etwas, das wir wissen
   sollten?», and sign up with an answer of two lines. (The example sessions are in the
   installation's language: German, unless you started it with `LANGUAGE_CODE=en`.)
   **Expect:** one optional box under the numbers, labelled with the question, and a line
   saying only the organising team sees the answer. The email in the terminal and the
   «Check your email» page do not show it. On the page the email links to, the box under
   **Change your sign-up** holds your answer; change only the answer and **Save**:
   «Saved: …», and no email. In the organiser area the session's sign-up table and its
   **Attendance list** show the answers, Anna Meier's and Sara Keller's too, the list
   with the question above the table.
8. Sign up so that three places or fewer are left.
   **Expect:** on the home page the session's «places left» chip turns amber, with a
   warning sign; with more places it is a plain outline with the people icon. The
   session's page shows the same chip under the date and under **Sign up** in the card,
   and its bar under «… of … places taken» turns amber (grey with more places, never the
   club colour).
   Fill the session (maximum 4), then sign up once more.
   **Expect:** the form is now headed **Waiting list**, with the sentence about how a
   freed place is given right under that heading, inside the card (on a computer too).
   The next page names the date and times under the title («Thu 24 Dec · 14:00–17:00»),
   shows «Full, waiting list open» in violet, and its second step says the link puts you
   on the waiting list. In the terminal the email's subject begins «Waiting list –
   please confirm your sign-up», its first sentence says the session is full, and its
   button reads **Join the waiting list**. Before opening the link, open the email's
   **Change or deregister** link instead.
   **Expect:** «Waiting list · not confirmed yet» in violet, the same sentence, a button
   **Join the waiting list** inside the card, and no **Add to calendar**. Tap the button.
   **Expect:** «You are on the waiting list» with a number, **See other sessions** first
   and **Change or leave the waiting list** under it. (A sign-up that fits shows the same
   page with the amber «Waiting for confirmation» and **Confirm sign-up**; with a session
   of the same title on another date, the confirmation email's subject ends with the
   date.)
   On the home page the chip says «Full, waiting list open» in violet with a numbered
   list, as it does under the date on the session's page, whose bar is violet too (the
   card says it in words), and the page of the waiting sign-up says «On the waiting
   list» in the same violet with the same list. Choose an
   amber, a green and a red club colour in turn: the three chips keep their colours,
   and «Today» («Heute») is a bold word with a calendar, never a filled pill.
   Deregister one of the families: the first waiting family moves up and gets an email.
9. **Add to calendar** and **Tell others** on the session page.
   **Expect:** at the end of the page, **More sessions**: up to three other coming
   sessions, those in the same category first, each with the home page's chips (Today
   or Tomorrow, Example, its places left or Full), and a link **All sessions**.
10. At the bottom of the page, tap **My sign-ups** («Meine Anmeldungen»). Type
   `anna@gmial.com` first, then the address you signed up with, and tap **Send me my
   sign-ups**.
   **Expect:** the same "Did you mean …?" hint as on the sign-up form; then «Check your
   email», with words that are the same whatever the address. In the terminal, one email
   listing your sign-ups for sessions still to come, by date, each with its button: to
   confirm one you have not confirmed yet, else to change or deregister, and the number
   on the waiting list where you are on it. Opening a button leads to that sign-up.
   Try an address that has not signed up, or one used only for the example sessions.
   **Expect:** the same page, and no email.
   Change a letter in the address of a sign-up's page (`/m/…`).
   **Expect:** with Docker, «This page does not exist» with **See upcoming sessions**
   and, under it, **My sign-ups**. Without Docker, with `DEBUG=1`, Django shows its own
   «Page not found (404)» instead: the friendly page shows only without `DEBUG`.
11. Switch the phone to dark mode.
   **Expect:** the pages follow (unless the look says always light).
12. Choose **Deutsch** / **English** at the bottom of the page.

## 5. Back as organiser

1. On the session's page, **Write to the families**: write a note, **Preview**, send.
   **Expect:** the email appears in the terminal, once per family.
2. In the summary card, **Attendance list**, then **Print**.
3. Make a session that starts today, or is already under way, with three confirmed
   families. On a phone, open the start page and, in **Coming up**, its **Record
   attendance** («Anwesenheit erfassen»). Tap **Here** («Da») for two families, tap one
   of them again, then reload the page.
   **Expect:** each tap saves at once: the check in the button fills, and the line above
   the list follows, e.g. «Da: 1 von 3 Familien · 2 von 7 Personen». After the reload the
   one family is still ticked. Once the session has started, **Mark everyone without
   “Here” as did not turn up** under the list marks the other two and says so. Printed,
   the list shows the squares, with a ✓ for the family that arrived, and no buttons.
4. Still on the phone, open **Sign-ups** («Anmeldungen») in the organiser area.
   **Expect:** each family is a short block, read from top to bottom without scrolling
   sideways: the name with the address under it (or «keine E-Mail-Adresse»), the session
   and its date, the people, and the status as a word with a coloured dot, followed by
   its marks, «Da» for the family who arrived in step 3. The heading row above the blocks
   keeps the box that selects all and sorts by name, session and status; sorted by
   status, the families still to confirm come first. **Sessions** («Anlässe») reads the
   same way, with each session's place, date and time, and how full it is.
5. Change the session's time.
   **Expect:** before you save, a note above **Save** says how many families will get
   an email; after saving, every family gets an email about the change.
6. Change the session's place.
   **Expect:** the note appears; it goes away when you put the old place back. Change
   the place again, tick **Only a correction – send no email** («Nur eine Korrektur»)
   and save.
   **Expect:** «The families were not told (only a correction).», and no email in the
   terminal.
7. Open **Sessions** («Anlässe»), then the start page.
   **Expect:** **Add session** («Anlass hinzufügen») is the first button above the list,
   coloured like **Save** (the club colour in dark mode); the three others stay grey. Your
   full session says «Full, waiting list open» in violet under its place, one with three
   places or fewer «… places left» in amber, and the bar under its «… of … places taken»
   takes that colour; every other bar is grey, never the link colour. **Coming up** on the
   start page shows the same chips beside the titles. Move one of the series' dates to
   yesterday and save: the list says «Has taken place», and on the families' page its
   date is a grey outline and «This session has taken place.» has a flag, not a clock.
8. On the session's page, **Call off session …** (the red button at the top). Write a
   reason, for example «No forest afternoon today because of the snow.», and confirm.
   **Expect:** the page first says how many families get an email and names those
   without an address. After confirming: «Called off. … told by email.»; an email to
   every family in the terminal, with the reason; the reason under «This session has
   been cancelled.» on the families' session page and on the page their email links
   to; the session's page offers a **Cancellation notice for the door**, and its card says
   «Called off on …» with the reason and keeps only **Poster** and **Attendance list**.
   The sessions list says «Cancelled» in red, and the families' page shows the date in
   grey. Selecting sessions in the list and **Cancel selected sessions** asks the same
   question.
9. On the start page, **Remove examples**.
   **Expect:** a confirmation page listing the example sessions; after confirming only your
   own session is left.

## 6. Needs a real server

These cannot be tested on your own computer:

- Real emails (set the mail settings, see **Settings** in the README).
- The WhatsApp link preview with the session's picture or the drawn link card.
- **Add to Google Calendar** (Google only fetches from a site on the internet).
- Reminders, which a scheduled command sends (see **Reminders**).
