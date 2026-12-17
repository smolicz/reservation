# reservation

A small sign-up system for clubs. An organiser publishes a session and shares
its link, for example in a WhatsApp group or on a poster with a QR code.
Members sign up with a name and an email address and confirm through a link in
an email; there are no accounts or passwords. The organiser sees how many
people are coming and who cancelled late or did not turn up.

Each club runs its own copy, in its own colours and with its own logo. The
organiser designs the look on one page, with a live preview: a ready-made
style or their own colours, fonts, corners, a header pattern, and the home
page as a list or as picture cards (see **Your club's look**).

The pages are in German and English; members can switch at the bottom of
every page. The German is Swiss Standard German throughout, Django's own
words in the organiser area included: «ss», never «ß», and «Speichern» on
every save button. Emails, posters and WhatsApp texts are in the club's
language (`LANGUAGE_CODE`), except the **My sign-ups** email, which is in
the language of the page it was asked on. Members can add a session to the
phone's calendar with **Add to calendar** and pass it on with
**Tell others**. On a phone, a **Sign up** bar with the places left stays
at the bottom of the screen on a session's page, over the page and within its
column, until the form comes into view, then steps aside, and stays aside
below the form; one tap takes the family to the form. It takes no room of
its own, so the description runs straight on to the form; without
JavaScript it always shows, and at the page's end the footer's links stay
above it. On a computer the details
stand on the left and the sign-up form beside them stays in view while the
family scrolls.

A mistyped address is the most common reason a sign-up never counts, so the
form helps: for "anna@gmial.com" it asks "Did you mean anna@gmail.com?" (real
providers such as mail.com or hotmail.es are left as typed), and the next page
names the address the email went to, with a link that brings the filled-in form
back to correct it. If something is missing, the form comes back with a short
list of what to fix at its top, each item a link to its field. Deregistering
asks once and says what will happen, for example that the places go to the
next family on the waiting list. A session that has taken place says so and
points to the coming ones. Every session page ends with **More sessions**: up
to three other coming sessions of the club, those in the same category first,
so a family who came from a shared link sees what else is on.

Every session in a list says whether a family can still come, the same way
whatever the club's colour: places free in a plain outline with the people
icon, three places or fewer in amber with a warning sign, a full session in
violet with a numbered list («Full, waiting list open»). «Today» and
«Tomorrow» are words in the text colour with a calendar, «Happening now» with
a clock: labels, not buttons. The home page, the spotlight, the date chips and
**More sessions** all show it, and so does the session page, under the date
and in the sign-up card, where the bar of places taken is grey, amber or
violet too, never the club's colour. The page of a sign-up on the waiting list
says «On the waiting list» in the same violet; one not confirmed yet says
«Waiting for confirmation» in amber with an hourglass. A session called off
or over shows its date in grey, and one that has taken place says so with a
flag: the clock only ever means a time.

A family that can no longer find its emails asks for them again on **My
sign-ups** (`/my/`, linked at the bottom of every page): it types its email
address and gets one email listing every sign-up for a session still to come,
in date order, each with its own link to change or deregister it (or to
confirm it, while that is still to do) and the number on the waiting list
where there is one. There is still no account: the email goes only to the
address typed, and the page answers the same whether the address is known or
not, so nobody learns from it who has signed up. A device may ask 10 times an
hour and an address gets at most 3 of these emails an hour; the example
sessions of `manage.py demo` are never listed.

## Try it on your computer

You can try everything on your own computer first, without a server, a domain
or a mail account. Emails are not sent; they appear in the terminal instead
(the plain text first, then the HTML version), so you can open the
confirmation links from there.

With [Docker](https://docs.docker.com/get-docker/) installed, run this in the
project folder:

```sh
docker build -t reservation .
docker run --rm --name reservation -p 8000:8000 \
  -e SECRET_KEY=try-it-out -e SITE_URL=http://localhost:8000 reservation
```

In a second terminal, create your organiser login:

```sh
docker exec -it reservation python manage.py createsuperuser
```

To see every screen at once, fill it with a sample club week: five example
sessions with sign-ups, one of them full with a family on the waiting list,
one cancelled and one in the past with a late cancellation and a no-show.
The command prints each session's link.

```sh
docker exec -it reservation python manage.py demo
```

It only fills an installation that has no sessions yet. If the club has no
cover picture yet, it also adds a drawn sample cover.

The organiser area's start page then shows **First steps**: give the club
its name, make it look like your club, add your first session and remove the
examples, each with a link to the right page and ticked off as you go. The
card goes away by itself once everything is done; **Hide these steps** puts
it away until you next sign in. **Remove examples** (in the card, or on any
example session's page) lists the example sessions, says how many sign-ups
go with them, and after one confirmation deletes them, their sign-ups, the
example categories no other session uses and the sample cover. It never
touches any other session or a cover you uploaded yourself, so you can also
try the examples on your server before the real sessions go in; an example
category one of your sessions uses stays as your own.
`manage.py demo --remove` does the same from the command line.

Then open <http://localhost:8000/admin/>, log in, and follow
**Your first session** below. Open the session's link to sign up as a member;
the email with the confirmation link is printed in the first terminal. Pages
are in German or English, depending on your browser's language; the sample
sessions, emails, posters and WhatsApp texts are in German unless you add
`-e LANGUAGE_CODE=en` to `docker run`. Everything is deleted when you stop it
with Ctrl+C.

Without Docker, Python 3.12 works too; see **Development** at the end.

## What you need

- A server with Docker (any small Linux server will do).
- A domain name pointing at that server, for example `anmeldung.example.ch`.
- An email account that can send through SMTP (host, user name, password).

## Install

```sh
git clone <this repository> reservation && cd reservation
cp .env.example .env
```

Open `.env` and fill in the domain, the site address, a secret key, the club
name and the email details. The site address (`SITE_URL`) is in every link
the site hands out: in emails, WhatsApp texts, posters and QR codes. It must
be the club's real address before anything is printed or shared. Then start
it and create the first organiser:

```sh
docker compose up -d
docker compose exec app python manage.py createsuperuser
```

The site is now reachable at your domain, with HTTPS set up automatically.

## Your first session

1. Log in at `https://<your domain>/admin/`.
2. Under **Sessions**, add a session: title, place, start, end and, if you
   like, the admission fee as text and a maximum number of people. The start
   and end use the device's own date and time pickers, in the club's local
   time. A one-day session's end moves with the start's date, and **Duration:**
   sets the end with one tap (**1 h**, **1½ h**, **2 h** or **3 h** after the
   start).
3. Save, open the session again and, under **Share**, copy the link or the
   ready **Message for WhatsApp** into your group (see **Sharing a session**
   below).

A session can also have a **Picture**: a JPEG, PNG or WebP file of up to
20 MB, straight from a phone. It appears in the session list on larger
screens and on picture cards, at the top of the session's page and in the
preview WhatsApp shows for the link; the list on a phone leaves it out. The site
makes it smaller and removes its location and camera data; the original file
is not kept, and a panorama keeps its middle part, three times as wide as it
is tall. Under
**Focus**, choose which part stays visible when it is cropped (top, middle or
bottom), and give a short description for people who cannot see it. Everyone
with the link sees the picture, so choose one without recognisable children,
or ask their parents first. **Remove picture** takes it away again. Changing
the picture sends no email.

**Categories** (for example "Toddlers", "School children", "Whole family")
help families find what suits them. Tick one or more on a session. To add one
without leaving the form, type its name under **New category**: it is added
and ticked when you save (if a category of that name exists, in capitals or
not, that one is ticked). **Edit categories (opens in a new tab)** below the
boxes leads to the list, where you rename and order them, while the form waits
in its own tab. As soon as coming sessions use at least two categories, the
home page shows a row of them under the heading: **All** and one entry per
category, so a family can show only, say, the toddler sessions. The chosen
category is in the page's address, so a link straight to it can be shared.
Each session shows its categories as small labels, on the home page and on its
own page. Copying a session copies its categories too. On a category's own
page you can choose a **Colour**: none, or one of seven that stay apart for
people who see colours differently. A small dot in that colour then stands
before the category's name in the row, on the labels and in the session
form's boxes; the name always stays, so the colour only helps the eye. Emails,
the calendar, the poster and the printed programme show no colours.

Under the colour you can also choose a **Sign**: none, or one of twelve small
pictures drawn for this app, such as a pram, a brush or a tent. It stands
before the category's name wherever the dot would, inside a disc of the
category's colour if there is one, so children who cannot read yet find
"their" sessions at a glance. The name always stays, and screen readers read
only the name; the month overview keeps its plain dots.

To promote a big event, tick **Show in the spotlight** on its session. The next
ticked session that has not started yet appears large at the top of the home
page, «Not to be missed», with its picture, date, place and a **Sign up**
button; it also keeps its place in the list, unless it is the very next session
anyway. A copy of the session starts without the tick.

To ask families something before a session, type one **Question for families**
(under **Places and fee**), for example "Allergies, or anything we should
know?". The sign-up form then shows one optional box labelled with it, under
the numbers, and a family can change or clear its answer on the page its
email links to, as long as it can change the numbers. The answers may be
health information, so only the organising team sees them: in the session's
sign-up table (type in an answer given by phone there), on a sign-up's own
page and under the names on the attendance list. They are never in an email,
a calendar, the programme or any page families or the public see, and the
history records that an answer changed, never what it says. They are deleted
the day after the session (see **Deleting old data**); from midnight after the
session's day no page shows them. The printed attendance list carries them
too: throw the paper away after the session. Copy and Repeat take the question
with the rest.

When a session with a maximum is full, its page keeps the same sign-up form
under the heading **Waiting list**, with a sentence inside that card saying how
a freed place is given, and families who sign up there join the waiting list.
Before they confirm, every page they look at says so: the page after the form
shows «Full, waiting list open» and that the link in the email puts them on the
waiting list; the email's subject begins with «Waiting list», its first
sentence says the session is full, and its button reads «Join the waiting
list»; their own page shows «Waiting list · not confirmed yet» and has no
calendar button yet. Unless your installation takes payments online, a sign-up
not yet confirmed can also be confirmed with a button on that page (a form,
never a link, so a link checker or a browser loading pages ahead confirms
nothing). The page after the form and the confirmation email name the date, so
two dates of a series are told apart; the subject adds it only when another
coming session has the same title. When they confirm, they see their number on
the list and, first, a button to other sessions; they can change their numbers
or leave the list, and take no places. When a place becomes free (someone
deregisters, a party gets smaller, you raise the maximum or delete a sign-up),
the first family on the list that fits gets it automatically and an email
saying so. The session list shows "Full, waiting list open", and **coming up**
and the attendance list show how many are waiting. You can also put a family on
the waiting list by hand in the sign-up table. If your installation takes
payments online, families are not moved up automatically; see
`docs/modules.md`.

A party larger than the whole session cannot sign up: the form says how many
places the session has. If the maximum is lowered below a party that has signed
up, its confirmation link opens its page, which says the same and lets it change
the numbers.

The organiser area's start page shows what is **coming up**: the next five
sessions, how full each one is, sign-ups not yet confirmed, and links to
**Share**, the **Poster**, the **Attendance list** and **Copy**. A session the
families see as full or with three places or fewer left carries their words
there too, «Full, waiting list open» in violet or «3 places left» in amber,
and its bar takes that colour; every other bar is grey. The sessions list and
a session's own page say the same, with «Cancelled» in red and «Has taken
place» for one that is over, and **Add session** is the list's main button,
first above it.
The lists of sessions and sign-ups say the same in a few cells per row (a
session's place, date, time and how full it is; a family's address, session,
people and status, with marks such as **Here** or did not turn up), and where
the list is narrow, on a phone or beside the menu, each row becomes a short
block, so nothing needs scrolling sideways.

**Copy** (**Copy session** at the top of a session's page) opens a new
session already filled in from that one: title, description, place, map link,
fee, maximum and picture. The date moves on by whole weeks to the next one
still ahead, at the same time of day, so a weekly playgroup lands on next
week's slot; a week that already has the same session is skipped. A note at
the top says what was copied; check the date and details, then save.
Nothing is saved, and no family sees anything, until you do. Sign-ups are
never copied.

**Repeat** (beside **Copy session**) makes a series in one go: choose every
week, every two weeks or every four weeks and a last day, at most a year ahead
(twelve weeks on is proposed), then **Show the dates**. Each date is listed
with a tick box, all ticked, at the same time of day; untick the holidays.
A date that already has the same session is shown as already there and is
never made twice. **Make** creates the ticked sessions, each an ordinary
session of its own with the same details, categories and picture, and
nothing else: no sign-ups, and nothing is sent to anyone. Changing one later
changes only that one. Each new session keeps its own copy of the picture,
so a large picture repeated many times makes the database grow.

**Print programme** (below **coming up**, and at the top of the session list)
opens an A4 page for the notice board: the club's name and logo, the sessions
of the next one, three or six months grouped by month, each with its day,
time, place and fee, and a QR code that opens the club's home page. With
many sessions the rows get more compact, so a typical quarter fits on one
page.

A saved session's page opens with a card: the day and time, the place, how
full it is (or, once called off, when and why), and the jobs **Write to the
families**, **Share**, **Poster** and the **Attendance list**. The form below
it is grouped under **What and where**, **When**, **Places and fee** and
**Picture**. Further down you see everyone who signed up. People
who answer some other way can be added by hand in the same table. Before the
session, the card's **Attendance list**, then **Print**, gives you a list of
everyone confirmed, sorted by name, with a box to tick as people arrive. At
the door, open the same list on a phone (on the day, **coming up** links it
as **Record attendance**) and tap **Here** as each family arrives; the
counts above the list follow at once. Once the session has started, the button
under the list marks every family without **Here** as did not turn up; you can
still correct one family with **did not turn up** on the session's page. **Late
cancellations and no-shows**, at the top of the session list, shows them
across all sessions and can be downloaded as a CSV file.

To call a session off, press **Call off session …** at the top of its page, or
select sessions in the list and choose **Cancel selected sessions**. A page
first says how many families get an email and names those without an address,
whom you tell yourself; an optional reason, such as "No forest afternoon today
because of the snow.", goes into the email and onto the session's page. A
session that has already taken place cannot be called off.

Changing the time or place of a session emails everyone signed up. Before you
save, a note above **Save** says how many families will get that email; tick
**Only a correction – send no email** to fix a typo without telling anyone.

**Write to the families**, in **Notes to the families** on a session's page
(and in its card at the top), sends a short note by email to every family
signed up, for example "Bring indoor shoes" or "We meet at the south
entrance". Tick **Also the waiting list** to
include families still waiting. **Preview** shows the email exactly as the
first family will get it, how many families it goes to, and the names of
those without an email address, whom you tell yourself. Each email has the
family's own link to change or cancel their sign-up. Sent notes are listed
with the time, the number of families and who sent them, and the session's
history records each one. A family on the waiting list also reads its place
on the list below the note. Pressing send twice sends the note once. If you
change the text or the waiting-list box after the preview, or a family signs
up or cancels meanwhile, the page shows the new preview and asks you to send
again. If an email could not be delivered, the list of sent notes names the
families not reached; sending the same note again within ten minutes goes only
to the families that have not had it yet.

**Year in numbers** (below **coming up**, and at the top of the session list)
is for the annual report at the general meeting: how many sessions were held,
how many families, children and adults came, people per month as a small
chart, the five best attended sessions, and the cancelled sessions, late
cancellations, no-shows and the share of places taken. Families are counted by
email address, sign-ups without one by name. In January it shows the year just
ended; any earlier year can be chosen at the top. **Print** gives a clean page,
and **Download as CSV** gives one row per session for a spreadsheet.

More organisers can be added under **Users**; tick **Staff status** and give
them the permissions for sessions, sign-ups and categories.

## Sharing a session

A saved session's page in the organiser area has a **Share** panel:

- **Link**, with **Copy link**.
- **Message for WhatsApp:** a ready message with the title in bold, the day
  and time, the place and the link. **Copy text** copies it; **Open in
  WhatsApp** opens WhatsApp with the message filled in, and you pick the chat.
  It gives no number of free places, because that soon goes out of date in a
  chat.
- **Poster (A4) with QR code** opens a page to print for a notice board or a
  door: the club's logo and colour, the title, date, place and fee, the start
  of the description, and **Sign up now** over a large QR code that opens the
  session, with the link written out below it. When the session has its own
  picture, the poster shows it as a band below the title, and the text never
  gives way to it: on a full poster the picture gets smaller or is left out.
  **Print without picture** leaves it out on purpose, for example to save
  ink. **QR code (PNG)** downloads the code alone, for your own flyers.
- **Share picture:** a picture in the club's look for WhatsApp status,
  Instagram or a chat (1080 × 1350, the shape these apps show whole): the
  session's picture or the club's cover, a date tile, the title, the day,
  time and place, and a QR code. **Share picture** opens the phone's share
  menu with the picture and the WhatsApp text; **Download picture** saves it.

When a session's link is pasted into WhatsApp, Telegram, iMessage or a
similar app, the preview shows the session's own picture. A session without
one gets a **link card** drawn in the club's look instead: the date tile,
the title, the time and place, the club name and the cover picture at the
side. The card follows every change to the session or the look by itself.

The link, the WhatsApp text, the poster and the QR code all use the address
in `SITE_URL`. Check that it is the club's real address before you print or
share anything: a poster printed with `http://localhost:8000` leads nowhere.

A cancelled session has no panel, only a **Cancellation notice for the door
(A4)**: the same poster with **Cancelled** in place of the QR code.

Members can pass a session on too. While places are left, its page has a
**Tell others** button that opens the phone's share menu, or copies the link
where there is none.

## The club calendar

Families can subscribe once to the whole club calendar instead of adding each
session by hand. The home page has a card, **Always up to date**, with two
links: **Subscribe in your calendar app** (Apple Calendar and Outlook) and
**Add to Google Calendar** (Google Calendar, which most Android phones use).
From then on, new sessions appear in their calendar by themselves, and moved
or cancelled ones change there too. Cancelled sessions stay in the calendar marked as cancelled, and
sessions stay for 60 days after they end. The calendar shows only what the
session pages show (title, time, place, fee, description and link), never who
signed up.

With a category chosen in the row on the home page (see **Categories** above),
the card offers that category's calendar instead, for example only the toddler
sessions, and keeps a smaller link to the whole club calendar. The category's
calendar is named "<club> – <category>" and keeps working if you rename the
category; if you delete the category, calendar apps report that it can no longer
be refreshed. To point a group at its own calendar, share the home page's link
with the category chosen.

Calendar apps fetch the calendar every few hours, so a change can take that
long to show up. Google fetches only every 12 to 24 hours, whatever the site
asks, and only from a site on the internet (not from `localhost`).

The calendar's address is `SITE_URL` followed by `/calendar.ics`. In
newsletters and group chats, link the home page instead: its card has the
subscribe links. A plain link to the `.ics` address only imports a copy that
never updates. The address shown at the end of **coming up** on the organiser
area's start page is for "subscribe by URL" in a calendar app.

Please try **Add to Google Calendar** once on the public site and check that
the calendar is added.

When the sessions on the home page span more than one month, the list has a
heading for each month.

Dates of a kind share one card. When three or more coming sessions have the
same title, place, fee, times of day and categories, as **Repeat** and **Copy
session** make them, the home page shows the first as its card and the others
right under it as small date chips, each with its places left or «Waiting
list». Up to three further dates show as chips; with more, the first two show
and a third chip, «All 11 dates», leads to the session's page, where **Other
dates**, under the description, shows the next four in one row (fewer on a
phone) with «All 11 dates» at its end, which opens every one. A chip names the
year only for a date a year or more away.
**More sessions** on another session's page shows such a kind once, at its
first coming date with a place left, or at its next date when every one is
full. Two sessions of the same name stay two cards, a date moved to another
time gets a card of its own, and an example never shares a card with real
sessions. The printed programme, the calendars, the emails and the
organiser's lists keep one entry per date.

## Reminders

A day before the deadline for deregistering (the session's **cancellation
cutoff**), every family with a place gets one reminder email: the session's
time and place, how many are coming, and the deadline, with a button to change
or deregister. With the usual cutoff of 24 hours that is two days before the
session. A family that cannot come can still deregister in time, without it
being recorded as late, and the place goes to the next family on the waiting
list.

There is no reminder for families on the waiting list, for the example sessions,
for cancelled sessions, or for families who got their place in the last day
before the deadline (they have just been told, or have just acted). If you move a session to a
later time, the reminder follows the new time. The sign-up's page in the
organiser area shows when its reminder was sent, or that none was needed.

Reminders are sent by a command that you schedule hourly, next to the daily
clean-up (see **Deleting old data**):

```
0 * * * * cd /path/to/reservation && docker compose exec -T app python manage.py send_reminders
```

It prints nothing when there is nothing to send, so cron only writes to you
when reminders went out or some could not be sent. The first time it runs it
reminds every family already within a day of its deadline. To see how many
would go without sending any, run it with `--dry-run`. A club that does not
want reminders simply does not schedule it.

## Your club's look

In the organiser area, open **Website → Appearance**. The page is in
sections (**Your club**, **Notice**, **Colours**, **Letters**, **Shapes and
header**, **Home page**, **Cover picture**, **Contact** and **Your
styles**); on a wide screen the previews sit beside them and stay in view as
you scroll, and on a narrower one they follow the form, with **See the
previews** at the top.

- **Tips for your page:** at the top, a box lists what could look better on the
  saved page (no contact address, a soft cover picture or logo, picture cards
  without pictures, a second colour that hardly shows, a header in a second
  colour so pale it hardly stands out from the page, a long welcome text, a
  notice that ended), each with a link to its field; a tip goes when its cause
  does, and nothing stops you saving.
- **Ready-made styles:** nine styles set the colours, background, letters,
  corners and header with one click. Forest, Lake, Berry, Sunshine, Coral and
  Slate have one colour and one font. Alpine, Meadow and Harbour show what
  goes well together: each pairs the club colour with a second colour, and
  the text with a different font for headings. Their buttons show both
  colours.
- **Feel:** after the ready-made styles (and **Your styles** and **Recently
  used**, when there are some), four buttons set the corners, the cards, the
  buttons, the header's edge and its pattern in one click: **Calm**,
  **Friendly**, **Playful** and **Sporty**, each pictured in the saved look.
  The colours, the letters, the header and the rest stay as they are, and
  each of the five can still be changed on its own below. The edge shows
  only with a coloured header. The button of the feel the form
  is in shows pressed. After the first press, **As before** puts back the
  five as they were before it (one step, the latest of your own); it hides
  while the form is in neither, for example after **Back** under **Try a
  new look**. An earlier look in one of the feels says so under **Recently
  used**, such as "Feel: Playful".
- **Try a new look:** right under **Feel**, before **Your club**, **Try a
  new look** mixes the colours, the letters, the shapes and the header into a
  new look whose parts go together, straight into the fields and the
  previews; press again for another. The previews then start at the top of
  the page, or, when only one or two colours changed, show the button. Under **Keep**, tick **Colours**, **Letters** or **Shapes and
  header** to leave that part as it is when you press again. When the logo
  has colours, **Colours from the logo** is ticked: the club colour is then
  one of the logo's own colours, and the second colour another of them or
  one that goes with it; untick it to draw from the whole colour wheel.
  **Back** steps back through the looks you tried, up to twenty, each press
  undone whole.
  Text size, dark mode, motion and the home page are
  never changed, and nothing is kept until you save. Like a colour you choose
  yourself, a mixed colour always keeps the text readable.
- **Your styles:** to keep a look of your own, such as "Summer" or
  "Christmas market", type its name under **Save this look as a style** at
  the end of the page and save. The style keeps the whole look: colours,
  fonts, background, corners, cards, buttons, motion, header, pattern, edge,
  layout, text size and dark mode. Its button then appears under **Your styles**, between the
  ready-made styles and **Recently used**, and puts the look back into the
  form and the previews with one click. Saving a name you already used (in
  any capitals) replaces that style in its place. Up to six styles are
  kept; **Remove styles** takes one away without changing the current look.
  An earlier look under **Recently used** that equals one of your styles
  carries its name.
- **A style for a while:** to wear one of your styles for a season, such as a
  winter blue in December, choose it under **Plan for a while**, pick the first
  and the last day, and save. On those days the families' pages, the emails,
  the pictures and the home-screen icon wear it; the day after, the site goes
  back to the look above by itself, with nothing to undo. Plans may not share
  a day, up to six are kept, and **Remove plans** takes one away. A plan keeps
  the style as it was when you planned it. While one runs, a note at the top
  of the page says until when; the organiser area and the previews keep the
  club's own look.
- **Pass a look on:** under **Your styles**, **Code of this look** shows the
  saved look as one line of text, such as
  `look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard`,
  and **Copy** puts it on the clipboard (where the browser does not allow
  that, the text is selected for you to copy). Like a style, the code holds
  the colours, fonts, background, corners, cards, motion, header, pattern,
  layout, text size, dark mode, edge, buttons and headings, and nothing else: no club
  name, no texts, no logo and no pictures. The header is `light`, `colour`
  or `second`; a site from before the second colour's header refuses a code
  with `second` rather than misread it. Older codes still work: one
  starting `look3/` with standard headings, one starting `look2/` also with
  filled buttons, one starting `look1/` also with the straight edge. Another club, or you on a second site, pastes it
  into **Paste a code**: the fields and the previews take the look at once,
  and it is kept only when you save (**Recently used** then keeps the look it
  replaced). While the fields differ from the saved look, "Not saved yet."
  shows below the code. Quotes, spaces and line breaks picked up from a chat
  or an email do not matter; a code that cannot be read, such as one cut
  short, is refused with a message and changes nothing. Organisers who may
  only view the appearance see the code and can copy it.
- **See it on a phone:** below the code, **See it on a phone** opens, in a new
  tab, a page with a QR code for the look in the form, saved or not. Scan it
  with the phone's camera: the site opens on the phone in that look, under a
  slim dark band that says it is a preview and until when, with **End
  preview**. Only that phone's browser sees it, for two days at most; everyone
  else keeps the saved look, and so do the organiser area, the emails and the
  pictures. The club's name, texts, logo and cover stay the saved ones. The
  page's link can be sent to the board as it is; it works for whoever opens
  it, so send it only to the people meant to see the look. Nothing is
  stored: the link carries the look, signed by the site so it can't be
  changed, and can't be taken back before its two days are over; after that
  it says the preview has ended. The link is built from `SITE_URL`, so the phone must reach that
  address.
- **Look on one sheet:** at the top of the page, beside **History**, **Look on one
  sheet** opens, in a new tab, one A4 page to print or keep as a PDF for whoever makes
  flyers, posters or pictures for the club elsewhere: the saved colours with their HEX
  and RGB codes (each with **Copy**), which text reads well on which colour, the fonts
  with where to get them and their licence, the sizes of headings and text, the logo on
  the page, on the club colour and on a dark page, with downloads of the logo and the
  home-screen icons, and the corners, cards, buttons and header drawn small. It shows
  the saved look, not changes still in the form. Where the pages draw a colour darker
  or lighter than the one chosen, both are on the sheet, with the reason. While a style
  for a while runs, the sheet says so and still shows the club's own look. Organisers
  who may only view the appearance can open it too.
- **Club colour:** to choose your own, type it (for example `#1f6f5c`) or use
  the colour picker. Text always stays readable, in light and in dark mode.
  Where your colour would be hard to read as a link, the site uses a slightly
  darker shade for links and says so after you save. Dark mode uses a lighter
  shade where needed, automatically, in the colour's own hue, so a navy stays
  blue rather than turning grey (the note under the colour field says so).
  Very light colours get a darker outline on buttons, so they keep their
  shape.
  Once a logo is saved, or as soon as you choose a new logo file, its main
  colours appear next to the colour picker under **From your logo**; one
  click makes a colour the club colour. The cover picture's main colours
  appear the same way under **From your cover picture** (only mid-tones: pale
  skies and dark shadows make poor club colours).
- **Second colour (optional):** many logos have two colours. A second colour
  is used sparingly, for the date of each session and the chosen category;
  buttons and links stay in the club colour, and so does the header unless
  you choose **Second colour** for it (see **Header**). Below the field are
  suggestions: colours from the logo and the cover picture that differ
  clearly from the club colour, and colours computed to go with it. **No
  second colour** removes it. It is adjusted for readability like the club
  colour, in light and in dark mode. The ready-made styles set it: Alpine,
  Meadow and Harbour their own, the others none.
- **Choices you can see:** the background, the font, the font for headings,
  the headings, the corners, the cards, the buttons, the pattern and the
  header's edge are cards, each with a small picture of the choice in the
  saved look's colours (the letters "Aa" in each font, a card in each
  corner, the band with each pattern and edge). Click a card, or Tab to the
  chosen one and move with the arrow keys; the previews follow. A click on a
  choice's name (such as **Corners:**) or on its part of a preview also puts
  the focus on the chosen card. Enter on a card does not save the page. Your
  own font for headings shows as a card only with a file, or while a code or
  a style chooses it without one. In forced colours the chosen card keeps its
  border; organisers who may only view the appearance see the choices as
  words.
- **Background**, **Font** and **Corners:** a plain or lightly tinted
  background, or **Soft glow** (two faint glows from the top corners, the club
  colour on the left and the second colour, or the club colour again, on the
  right; only as strong as all text on the page stays readable, and plain on
  paper and where a device asks for more contrast); square, soft or round
  corners; and one of five fonts:
  **Standard** (each device's own letters), **Rounded** (Nunito),
  **Classic** (Literata), **Modern** (Figtree) or **Easy to read**
  (Atkinson Hyperlegible Next, made for readers with low vision). The four
  named fonts come with the app, so every family sees the same letters and
  nothing loads from other servers. Emails use similar fonts that mail
  programs already have.
- **Font for headings:** **Same as the text** (the default), or one of the
  same five fonts for the club name, the page titles and the session names;
  everything else stays in the text font. A clear contrast works best, for
  example **Classic** headings with **Modern** text. Posters, the printed
  programme, the share picture, link previews and the home-screen icon use
  it too. The ready-made styles set it: Alpine, Meadow and Harbour their own,
  the others **Same as the text**.
- **Cards:** how the boxes on the families' pages (the welcome, each session,
  the spotlight, the sign-up form) stand out: **Soft shadow** (the default),
  **Outlined** (a thin line, no shadow) or **Bold** (a thick outline in the
  text colour and a solid shadow in the club colour, for a playful look); the
  ready-made styles leave this choice as it is.
- **Motion when scrolling:** **No motion** (the default), **Fade in** or
  **Rise** (each session, the spotlight and the calendar box fade in, or fade
  in and rise a little, as families scroll them into view); phones and
  computers set to reduce motion, printed pages and the editor's previews stay
  still, so try it on the real home page, and the ready-made styles leave
  this choice as it is.
- **A small celebration when a sign-up is confirmed:** ticked by default.
  When a family opens the link in their email and gets their place, the
  green circle settles in, the tick draws itself and a few pieces of
  confetti in the club's colours fly out from behind it and fade, once, in
  about a second; nothing waits for it and nothing is covered. Opening the
  same link again within ten minutes celebrates too (a mail program may
  have opened it first); later visits, the waiting list and the closed page
  stay quiet. Phones and computers set to reduce motion and
  printed pages get the plain page; high-contrast colours show no confetti
  (the tick still draws itself). Untick it for
  the plain page for everyone. It is a page setting, not part of the look:
  styles, plans, earlier looks, codes and **Try a new look** leave it as it
  is, and the previews do not show it.
- **Header:** the band at the top of every page is either light, or in the
  club colour with the club name in white or dark letters, whichever reads
  better, or in the **Second colour**, for a club whose second colour is the
  one it is known by (navy over gold buttons, say). In dark mode a coloured
  band is a deep shade of its colour, but a light yellow or orange band stays
  light, with dark letters. A logo sits on a small white plate on a coloured
  band, so dark logos stay legible; a logo drawn in white letters only
  disappears on its plate, more often on a dark band. On Android phones the
  browser bar, and the bar of the app added to the home screen, take the
  band's colour; the home-screen icon keeps the club colour. Buttons, links,
  emails and the share pictures keep the club colour whatever the header.
  Without a second colour, **Second colour** shows the club colour's band and
  a note under the field says to choose one first; the choice is kept, so a
  second colour chosen later brings the band back. A very pale second colour
  (white, a pale yellow) hardly stands out from the page: a tip says so.
- **Pattern:** a quiet pattern (**Dots**, **Waves** or **Confetti**) at the
  end of the header band, in a tone of the band's own colour. It fades out
  before the club name, which always stays readable, and it is left out when
  printing and for visitors who use high-contrast colours.
- **Edge of the header:** with the header in the club colour or the second
  colour, the band can end in a **Curve** (one shallow arc), a **Slant**
  (lower at the right) or a **Wave** (a row of soft waves) instead of a
  **Straight** line. The club
  name stays where it was, and a notice or cover picture right below the band
  starts under the shape. Printed pages, browsers that cannot cut shapes and
  visitors who use high-contrast colours see the straight band; with the
  light header the edge is always straight. The ready-made styles leave this
  choice as it is.
- **Buttons:** how the main buttons on the families' pages look (**Sign up**,
  the spotlight's button, **Add to calendar** after confirming): **Filled**
  (the default, in the club colour), **Tinted** (a light shade of the club
  colour with the words in a deeper one), **Outlined** (a line in the club
  colour, filled with the light shade under the mouse; the other buttons' lines
  get thinner, so the main one still stands out) or **Bold** (a thick line in
  the text colour and a solid shadow in the club colour, like the bold cards).
  The shades are worked out from the club colour so the words stay readable, on
  the light and the dark pages, in the club colour's own hue. The bar at the
  foot of a phone's screen is always filled. Printed pages show the buttons as
  before (printing leaves out only the forms, the bar at the foot of a phone's
  screen and the spotlight's button), and visitors who use high-contrast
  colours see their system's buttons with a line. The ready-made styles leave
  this choice as it is, and **Try a new look** picks bold buttons only together
  with bold cards.
- **Headings:** how page titles and session names look on the families'
  pages, right after **Font for headings**: **Standard** (the default),
  **Large** (the page title about a third larger and heavier, set a little
  tighter, the section headings and session names a step larger) or
  **Capitals** (page titles, section headings, session names and the club's
  name in capital letters with a little space between them, a size smaller
  so long German words still fit). Capitals only change how the text looks:
  it stays as you typed it, and "ß" shows as "SS". With **Larger text**, on
  phones narrower than 360 pixels the session names in the lists are a step
  smaller, so that long words like "Waldnachmittag" stay whole; at the usual
  size they fit as they are (in **Capitals** below 328 pixels with their
  letters a little closer). The dates and the small **Other dates** and
  **More dates** labels keep their usual look; so does a welcome first line
  of more than 90 characters in **Capitals** (in **Large** it turns extra
  bold). Printed pages, emails, the poster, the programme, the
  share pictures, the organisers' pages and the server-error page keep the
  usual headings (the page for an address that does not exist follows the
  style). The ready-made styles and **Try a new look** leave this choice as
  it is; your styles, plans, **Recently used** and the look's code keep it.
- **Your own font for headings:** right after **Font for headings**, upload one
  font file (WOFF2, WOFF, TTF or OTF, at most 400 KB) and the club name, page
  titles and session names use it on the families' pages, the poster, the
  printed programme and **Look on one sheet**; the upload chooses **Your own
  font** by itself. The editor checks that the file really is a font in one of
  these formats (a file that only looks like one is refused before anything
  opens it), that it is not too large, and that it has every letter A–Z and
  a–z, Ä Ö Ü ä ö ü and the digits; if not, it names what is missing. Under
  **Current font** it shows the font's name and a line in it. Choosing another
  font keeps the file; **Remove your own font** deletes it, and headings that
  used it go back to **Same as the text**. The share picture, link previews,
  the home-screen icons and emails keep the text font, and a style or look
  code with **Your own font** shows the text font where no file is stored.
  Upload only a font whose licence allows its use on a website; **Look on one
  sheet** offers no download of it, as many web fonts may not be used for print.
- **Layout of the home page:** **List** (the default) shows the sessions one
  below the other. On phones the list shows each session as a compact row,
  without its picture: the date beside the title, the details below; picture
  cards show the pictures. **Picture cards** shows each session's picture large,
  with the date on its edge and the details below it, in up to three columns
  on wide screens and one on phones. A session without a picture gets a
  quiet panel in a tone of the club colour, with the header's pattern if one
  is chosen. Cards suit a club whose sessions mostly have pictures. The
  ready-made styles leave this choice as it is, and **Recently used** keeps
  it with each earlier look. Printed, the home page is a plain list.
- **Month overview:** tick **Show a month overview**, right after the layout,
  for a small calendar above the list for each month with coming sessions, up
  to three months. A day with sessions has a dot for each (up to three), in
  its category's colour or the club colour, and a tap on it jumps to its first
  session; today has a ring and the days before it are quieter. It shows the
  same sessions as the list, so a chosen category shows only its days; when
  more months have sessions, a line under the calendars says they are in the
  list. On phones and with the list layout the calendars sit one below the
  other, with picture cards on a wide screen side by side. It is left out when
  printing. It is a page setting, not part of the look: styles, plans, earlier
  looks and codes leave it as it is.
- **Text size:** **Standard** (the default) or **Larger**, which makes all
  text on the members' pages about an eighth bigger, for clubs with many
  older members; spacing and buttons grow with it, and members can still
  zoom further in their browser. Picture cards then need more room, so on
  middling screens they may show one column fewer. The organiser area,
  emails, posters and the printed programme keep their sizes. The
  ready-made styles leave this choice as it is, and **Recently used** keeps
  it with each earlier look.
- **Dark mode:** **Follow the device** (the default) gives phones and
  computers set to dark mode a dark version of the pages. **Always light**
  keeps the members' pages light, for a logo or cover picture that does not
  suit a dark page, and also asks browsers that darken websites on their own
  to leave them alone; a note above the previews then says so. **Always
  dark** makes them dark on every device, the same dark version, for a club
  whose look is dark. On dark screens the club colour keeps its hue: a navy
  stays blue instead of greying out, and a light yellow or orange header stays
  light, with dark words. A logo with a transparent background whose outline is
  mostly dark (dark words, say) gets the club-colour header's small white
  plate on dark screens, in the header and on the welcome card; a logo with a
  light outline does not, nor does a printout. The site decides when you save
  the logo, so a newly chosen logo shows in the previews without its plate
  until you save. Light pages are unchanged. Both previews stay: each shows what a phone
  in that mode gets, and the one that shows the other mode's page says so.
  Printed pages are always
  light, and so are emails, the printed programme and the poster. The
  organiser area keeps its own light and dark switch. The ready-made styles
  leave this choice as it is.
- **Logo:** a PNG, JPEG or WebP picture of at most 300 KB. It appears at the top
  of every page, in the organiser area, in emails, on posters and in link
  previews, for example in WhatsApp. Some mail programs, such as the classic
  Outlook for Windows, do not show WebP, so PNG or JPEG is safer for emails.
- **Logo only in the header:** tick it if your logo already contains the
  club name, as a crest with the name round it or a wordmark does. The
  header of the members' pages then shows the logo alone and larger (56
  instead of 40 pixels tall), without the name beside it; screen readers
  still read the club name. A very wide logo shrinks to fit a phone's
  screen. Without a logo the header shows the club name; the tick is kept
  for a later logo. Posters, the printed programme, the share picture, link
  previews and the home-screen icon still name the club in text, and emails
  already show the logo alone. The previews follow the tick at once.
- **Cover picture:** a wide photo of your club, shown across the top of the
  home page, with the welcome text on a card just below it. A JPEG, PNG or
  WebP file of up to 20 MB, straight from a phone; the site makes it smaller
  and removes its location and camera data. **Focus** chooses which part stays
  visible on wide screens and on phones, and the two frames next to it show
  both. Pages without a picture of their own also use it in link previews,
  for example in WhatsApp. Choose a picture without recognisable children,
  or ask their parents first. **Remove cover picture** takes it away again.
  **How the picture sits** offers three ways: **Band across the page** (as
  described), **Large picture**, taller and with the welcome card resting
  on its lower edge, but never more than 50 % of the screen's height, so the
  first session starts in a laptop's first screen (on a short screen, such as
  a phone held sideways, it still shows at least as much picture as the band), and
  **Beside the welcome text**, which puts it in the welcome card: beside the
  text on wider screens, above it on a phone and in the editor's narrow
  previews. Without welcome text or a logo, beside shows the band. Like the
  focus, the choice is the club's, not part of the look: styles, plans and
  look codes leave it as it is.
  **Colours of the picture** can bring a busy phone photo into the club's
  colours: **As taken** leaves it alone, **Soft tint** lets its colours lean
  towards the club colour, and **Club colours** makes it a duotone, its dark
  parts in a deep shade of the club colour and its light parts in a pale
  shade of the second colour (or of the club colour without one). The
  browser draws the tint, so the file stays as it is: link previews, the
  share picture, the poster and the two frames next to **Focus** show it as
  taken, and so do older browsers and forced-colour modes (such as Windows'
  contrast themes). In dark mode the tinted picture is dimmed a little, as
  every picture is. Like how it sits, it belongs to the picture: styles,
  plans and look codes leave it alone.
- **Colours of the session pictures** (under **Home page**, after the month
  overview) offers the same three choices for the pictures of the sessions:
  on the picture cards and in the list, in **Not to be missed** and large on
  a session's page. Photos from a phone, a stock picture and a scanned flyer
  then read as one set: **Soft tint** lets their colours lean towards the
  club colour, and **Club colours** makes each a duotone in the club's
  colours, as the cover's. The example sessions' pictures take it too, so
  the home preview shows it at once (the session page's preview has no
  picture). The browser draws it, so the files stay as they are: link
  previews, the share picture, emails, the poster and the programme show the
  pictures as taken, and so do printed pages, forced-colour modes and a
  browser that cannot draw the filter (only Chromium was measured). In dark
  mode the pictures are dimmed a little, as always, and a cancelled
  session's picture stays grey. The choice is for every picture at once,
  not per session. It is not part of the look: styles, plans, earlier looks,
  look codes and **Try a new look** leave it as it is.
- **Club name:** leave it blank to use `CLUB_NAME` from `.env`.
- **On the home screen:** members can add the site to their phone's home
  screen, where it opens like an app. The icon is drawn from the saved look:
  the logo on a white tile, or the club name's first letter in the font for
  headings on the club colour. The row shows how it looks on an iPhone and
  on Android.
- **Welcome text:** a few words at the top of the home page. **Style of the
  welcome text** can show its first line as a headline: large, in the font
  for headings, with the lines after it in the usual size below (a first line
  of more than 90 characters is set a little smaller). A short first line
  works best. Like how the cover sits, the choice belongs to the text, not to
  the look: styles, plans and look codes leave it as it is.
- **Notice:** one short line for every family, such as "Summer break until
  12 August", shown in a band in a tint of the club colour under the header
  of every members' page (not in emails, posters or the printed programme);
  with a date under **Show until** it disappears by itself after that day,
  and the previews show it as you type.
- **Contact:** **Email for questions** appears at the foot of every page,
  below the sign-up and waiting-list forms (also on a session that has taken
  place or was cancelled) and on the printed programme. Every email to
  families then gives it as the address for replies and ends with
  "Questions? Just reply to this email."; the emails still come from
  `DEFAULT_FROM_EMAIL`, since mail sent in the club's own name from this
  server would fail the spam checks. Use a club address rather than a
  private one: it is shown publicly. **Links** takes up to three web
  addresses, one per line, each starting with `http://` or `https://`: the
  club's website, Instagram or Facebook page, for example. They appear at
  the foot of every page, named after the site (Instagram, Facebook,
  YouTube, TikTok, LinkedIn, WhatsApp) or else by the address without
  `www.`, such as `turnverein-muster.ch`. The previews show both once saved.

The preview shows the home page in light and dark mode, with your real
upcoming sessions, and the confirmation email members receive; **Show**
switches the two pages to a session page. It follows your changes as you
make them, including the club name, the welcome text and its style, the
cover's focus, how it sits and its colours, and a new cover picture you have
chosen but not yet saved (nothing is uploaded before **Save**). Click a part
of a preview, such as the header, the cover or a session, and the page jumps
to its setting and outlines it for a moment. Once you save, members see the
new look straight away.

The previews also go the other way and show what you change. Move to a
field, with the mouse or the Tab key, and both page previews scroll to the
part it changes and ring it for two seconds (inside its edges when it is as
wide as the preview, such as the header or the notice): **Buttons** or the
club colour bring a session's button into view, **Second colour** a date
tile, **Cards** a session card, **Font for headings** the heading; the
notice and the cover show themselves. After a change, once the previews
have reloaded, they show that part again (typing the club name or a text
shows it without the ring), also while you compare with the saved look.
A change with no single part (background, font, text size, dark mode,
motion) and **Show the saved look** keep the place you were looking at.
The page switch starts at the top, and a style usually does too, as does
any whole new look (an earlier look, a pasted code, **Try a new look**);
one that differs from the form in only one or two settings shows that part
instead. A part only the other page has, such as the cover while the
session page shows, switches the page once, as you would; a part neither
page shows, such as a notice you have just emptied, keeps the place. The
email preview, the editor page and the preview column never move; with
reduced motion set on the computer the previews jump instead of gliding,
and the ring does not fade.

**Show the saved look**, beside **Show**, appears once you have changed
something. Press it and the three previews show the club's look as last
saved, with a line that says so; press it again and your changes are back,
exactly as before. Nothing is saved or lost by pressing it, and the form
stays as it is. Any other change (typing, a style, **Try a new look**) ends
the comparison, and the previews show that change; a change that brings
nothing new, such as a style the form already has, keeps it. The page switch
keeps it too, with the saved look of the other page, and the browser's
**Back** ends it. One limit: a new cover picture chosen but not saved yet
still shows in the page previews while you compare, on the saved look.

**Recently used**, below the ready-made styles, keeps the last six looks you
replaced, with the date each was in use until. Each is named by what it does
differently from the saved look: one of your styles by its name, a
ready-made style by its name and up to two of the things it changes beyond
it, any other look by up to two of its differences, largest first, and
how many more (for example «Light header · Font: Classic · and 2 more
settings»); a look that differs only in its club colour shows that
colour. Headings drawn in the same font are not named as a difference.
One click puts an earlier look back into the form (and the preview), to
compare or to undo; nothing changes for members until you save.

Every style button, in the ready-made styles, your styles and **Recently
used**, shows a small picture of its look before its name: the page in its
colour (with the soft glow's corners, if it has them), the header band in the
club colour, the second colour or light, with its edge, a card with the look's corners and card
style, «Aa» in the font for headings, and the club colour as a small button
with the second colour as a dot beside it. The colours are the readable
shades the site would use, and a look kept dark is drawn dark. A ready-made
style's picture shows its own choices with soft cards and a straight edge,
since a click keeps yours. The picture is decoration only: screen readers read
the name, as before.

Emails to members carry the club's colours, a matching font and the logo too, with the club
name and the session's name in one matching the font for headings; each one also has a
plain-text version for mail programs that prefer it.

Members' pages change smoothly in current browsers: opening a session from
the list moves its date into place. Visitors who have asked their device to
reduce motion get plain page changes.

When something goes wrong, members see a short page in the club's look
instead of a technical error: for a link that leads nowhere, for a form that
stayed open too long (with a button that opens the page again), and for a
fault on the server.

## Update

```sh
git pull
docker compose up -d --build
```

## Backup

All data is in one file. Make a copy and take it off the server:

```sh
docker compose exec app sqlite3 /data/db.sqlite3 ".backup /data/backup.sqlite3"
docker compose cp app:/data/backup.sqlite3 ./backup.sqlite3
```

To restore, stop the application, copy the file back to `/data/db.sqlite3`
and start it again.

## Deleting old data

Names and email addresses of sign-ups are deleted once the session ended more
than `SIGNUP_RETENTION_DAYS` days ago (365 by default). This happens when the
following command runs, so schedule it daily on the server with `crontab -e`.
The same command first clears the answers to a session's question once the
day the session ended is over (local time), and says how many it cleared, so
the run at 03:15 deletes them the day after the session; the pages stop
showing them at midnight even if the command has not run yet.

```
15 3 * * * cd /path/to/reservation && docker compose exec -T app python manage.py purge_old_signups
```

## Privacy page

Every page links to a privacy page at `/privacy/`. In plain words, it tells
members what is stored, why, who sees it, when it is deleted and whom to
write to with questions: the `PRIVACY_CONTACT` address; if that is not set,
the club's **Email for questions** under **Appearance**; if neither is set,
`DEFAULT_FROM_EMAIL`. It also says that the site uses only technical
cookies and loads nothing from other servers, and what **My sign-ups**
keeps for an hour to limit misuse: the device's address and a coded form
of the email address typed. Whoever runs the server can name someone else
with `PRIVACY_CONTACT`, when the person responsible for data protection is
not the one answering everyday questions.

## Settings

All settings are environment variables in `.env`.

| Variable | Meaning | Default |
|---|---|---|
| `SITE_DOMAIN` | Domain the web server answers on | required |
| `SITE_URL` | Full address, used in emails, WhatsApp texts, posters and QR codes | required |
| `SECRET_KEY` | Long random text; `openssl rand -hex 32` | required |
| `CLUB_NAME` | Name shown on pages and in emails, unless one is set under **Appearance** | `Verein` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Mail server | port `587`, TLS on |
| `DEFAULT_FROM_EMAIL` | Sender address | `noreply@localhost` |
| `TIME_ZONE` | Time zone for all dates | `Europe/Zurich` |
| `LANGUAGE_CODE` | Language of emails (but **My sign-ups**, which answers in the page's language), WhatsApp texts, posters and sample sessions, and the default for pages (`de` or `en`) | `de` |
| `SIGNUP_RETENTION_DAYS` | Days to keep sign-ups after a session | `365` |
| `PRIVACY_CONTACT` | Address for privacy questions, shown on the privacy page | the club's **Email for questions**, else `DEFAULT_FROM_EMAIL` |
| `DATABASE_URL` | Database location | SQLite file in `/data` |

Without `EMAIL_HOST`, emails are printed to the log (`docker compose logs app`)
instead of being sent, which is useful for trying things out.

### Using PostgreSQL

SQLite is enough for a club. For a larger installation set
`DATABASE_URL=postgres://user:password@host:5432/dbname` in `.env` and restart.
Existing SQLite data is not moved over automatically.

## Example: Google Cloud

1. In Compute Engine, create a VM: machine type `e2-micro`, region
   `europe-west6` (Zurich), Debian or Ubuntu image, 10 GB disk, and tick
   **Allow HTTP traffic** and **Allow HTTPS traffic**.
2. Under **VPC network → IP addresses**, reserve a static external address for
   the VM, and point your domain's A record at it.
3. Connect with SSH and install Docker: `curl -fsSL https://get.docker.com | sudo sh`.
4. Follow **Install** above.

Google Cloud blocks outgoing mail on port 25. Use your mail provider's port
587, which is the default here.

## Extending

Sign-up identity, notifications and payments are replaceable modules; see
[docs/modules.md](docs/modules.md). A notifier gets the club's **Email for
questions** as `message.reply_to` (empty when none is set); the built-in email
notifier sends it as the `Reply-To` header, and your own may ignore it.

## Development

```sh
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
DEBUG=1 pytest
DEBUG=1 python manage.py migrate
DEBUG=1 python manage.py createsuperuser
DEBUG=1 python manage.py runserver
```

After changing any text, update the German translation:

```sh
DEBUG=1 python manage.py makemessages -l de --ignore ".venv/*" --ignore "tests/*" \
  --ignore ".superpowers/*" --ignore "staticfiles/*" --no-location --no-obsolete
# translate the new entries in locale/de/LC_MESSAGES/django.po, then
DEBUG=1 python manage.py compilemessages -l de --ignore .venv
```

## Licence

MIT, see [LICENSE](LICENSE).

The fonts Nunito, Literata, Figtree and Atkinson Hyperlegible Next are
licensed under the SIL Open Font License 1.1; each licence sits next to its
font files in `theming/static/theming/fonts/`.
