# Feature checklist

What the reference salon page (salonkee.ch, "Caeles Beauty", read on 9 December
2026) shows or switches on, and where each part is in this system. "Page" is
the salon's public page; "back office" is `/admin/`.

## Salon page

| On the reference page | Here |
| --- | --- |
| Name, slogan, address, cover picture, logo | Page header (salon profile in the back office) |
| "Neu" badge | "New" badge for the first three months after the salon is created |
| Buttons: gift voucher, special offers, book | Same three buttons, plus call, WhatsApp, directions, save as favourite |
| "Wichtige Informationen" box | "Important information" box (salon setting) |
| Category tabs "Alle Dienstleistungen", … | Category tabs; without JavaScript they jump to the category |
| Services with "Ab 130 CHF", duration, "Auswählen", "0 ausgewählte Dienste / Weiter" | Services with price or "from" price, duration range, "Choose" boxes and a "Continue to booking" button |
| Services with variants (for example cleansing 60 min / with face massage 90 min) | Service variants, each with its own duration and price |
| Services bookable only by phone | Services not bookable online show "by phone" |
| Shared equipment (the diode laser used by 18 services) | Rooms and equipment: a booking uses them for its whole time |
| Description with "Mehr anzeigen" | "About" section |
| Opening hours, phone, website, Facebook, Instagram | Opening hours with today marked, "open now", contact, social links, map |
| Pictures (13) | Gallery |
| Reviews: count, overall, staff and ambience stars, histogram, verified, sort by rating or date, "Bewertung hinzufügen" | Reviews with overall, team and ambience stars, "would come again", stars per level, verified visit, sort (relevance, newest, best, lowest), filter by stars, pinned first, replies, "write a review for a past visit" |
| Footer: AGB, Datenschutz, Cookie-Richtlinie with "Präferenzen", Inhaltsrichtlinie, Impressum | Terms, privacy policy (with a cookies section) and imprint pages (salon's own text or a default); review rules page (who may review, what is shown, what is not published, replies, removal). No cookie preferences: only cookies the page needs are set (language, form protection, sign-in, favourites), so there is nothing to choose |
| `?lang=de` in the address, language alternates, canonical | Same: `?lang=`, hreflang alternates, canonical link |
| schema.org data: business, breadcrumbs | Business (type from the kind of business), address, geo, hours, rating, breadcrumbs (platform › place › salon in multi mode) |

## Compared again on 10 December 2026

The reference page was read again on 10 December 2026 and each part it
showed was compared with this system:

| On the reference page that day | Here |
| --- | --- |
| "Caeles Beauty", tagline, address, review count, "Neu", cover, six pictures and "Mehr anzeigen" | Page header with name, tagline, address, stars and count, "New" badge, cover and logo; gallery |
| "Geschenkgutschein", "Sonderangebote", "Termin buchen" | Same three buttons |
| "Einloggen", "DE" | Customer sign-in by emailed link ("My bookings"); language choice (de, fr, it, en) |
| "Wichtige Informationen": certified staff, parking, tram stop, payment methods (TWINT, card, cash), cancel 24 hours ahead | "Important information" box (the salon's own text); the cancellation deadline in hours and the policy text; the till takes cash, card, TWINT, other and gift vouchers |
| Category tiles "Alle Dienstleistungen", "Gesichtsbehandlungen", "Körper", "Haarentfernung", "Nägel, Hände & Füße", "Massage & Spa", "Augenbrauen und Makeup" | Category tabs with "all services" |
| Nine service groups; each service with its price, some "Ab", and "Auswählen"; "0 ausgewählte Dienste", "Weiter"; "Mehr anzeigen" on the permanent make-up services' texts | Categories with services, price or "from" price, duration, "Choose" boxes, the count of chosen services and "Continue to booking"; each service's own text shown under it |
| "Beschreibung" | "About" section |
| "Öffnungszeiten": Monday to Friday, Saturday, Sunday closed | Opening hours per day, today marked, open or closed now |
| "Kontakt": address, phone, "Webseite öffnen", "Facebook öffnen", "Instagram öffnen" | Contact with address, phone, website, Facebook, Instagram, TikTok, WhatsApp and a map |
| "Bewertungen (3)": "Gesamt 5", "Endergebnis", "Ambiente", "Personal", 5 to 1 stars with counts, "Verifiziert" on each, sort by rating or by date, "Mehr anzeigen", "Bewertung hinzufügen" | Reviews with overall, team and ambience stars, stars per level with counts, "verified visit", sort (relevance, newest, best, lowest), filter by stars, all reviews on their own page, "write a review for a past visit" |
| Footer, salon part: AGB, Datenschutz, Cookie-Richtlinie with "Präferenzen", Inhaltsrichtlinie, Impressum | Terms, privacy policy (cookies section), imprint, review rules (see the table above) |
| Footer, platform part: Support, Team & Jobs, "Ihr Geschäft hinzufügen", the platform's social links, countries, copyright | Pages of the company that runs the platform, not of the salon. In many-salons mode the platform's own page is the salon directory; the operator adds salons in the back office or with `create_tenant` |
| Breadcrumb: Salonkee › Épilations › Canton de Zurich › Zurich › Caeles Beauty | Breadcrumb in the page data: platform › place › salon (many-salons mode); salon alone in one-salon mode |

Two parts were missing and were added on that day: the review rules page
(40e3d3a) and the number of chosen services next to the booking button
(ea808ed).

## Compared a third time: the page as the browser builds it, and the booking flow

The comparison above was made from the page as the server sends it. Parts
of the page are built by its script, so on the same day the page was opened
in a browser (Chromium), the data the script carries was read in full (67
salon fields, 62 services, the reviews, the team), and the booking flow was
followed up to the sign-in step, without booking anything:
a bundle chosen, a variant chosen, the checkout page, the team member list, a day and a time.

| On the reference page | Here | Commit |
| --- | --- | --- |
| Bundles (`isBundle`): "Manicure & Pedicure" with "Auswählen" opening "Wähle eine Option aus": "ohne Lack" 135 CHF and "mit Lack" 160 CHF, each with its services ("Manicure \| Pedicure") and total minutes; the note that prices are for the chosen services and may change if others are agreed | Bundles: one or more options, each with its services (and variants) and one price; listed in their category with each option's services, total time and price, a "Choose" box and the same note; booked as those services with the bundle price shared out; the team books them too | dbbac53 |
| "Sonderangebote ansehen" under a service that has a package | "See the special offers" under each service with a package, leading to that offer | dbbac53 |
| Checkout: each service listed with its own "Mitarbeiter auswählen", duration and "Entfernen"; the list offers "Freier Mitarbeiter" and only the people who do that service, each with their time; "Hinweis: Die Preise können je nach Mitarbeiter variieren." (`sameEmployeeRequired = 0`) | With several services: "No preference" or one person for all, or a team member for each service, each list showing only those who offer it with their own time and price, and the same note. Team members then take turns, each busy only for their own service; when nobody offers all chosen services they are shared out by themselves. Calendar, moving, emails and the yearly report follow each one's part | e80c1cd |
| Texts in four languages (`slogan`, `description`, `salonMessage`, service and abo names and descriptions each as {en, fr, de, it}) | Tagline, description, important information, and names and descriptions of categories, services, variants, packages and bundles in German, French, Italian and English; the main text where one is empty | 6824566 |
| Month calendar; times every 15 minutes | A week strip with the number of free times per day and arrows to other weeks; times on the salon's grid (15 minutes at that salon) | – |
| A day without times: the salon's phone and "Warteliste" | The salon's phone and "Join the waiting list for this day" | 98d4900 |
| After choosing a time, "Anmelden oder registrieren": e-mail, "Weiter mit Facebook", "Google", "Apple"; reCAPTCHA | Booking as a guest with email confirmation, or signed in by an emailed link; "Continue with Google / Facebook / Apple" for each provider whose keys the operator sets ([social-sign-in.md](social-sign-in.md)). No reCAPTCHA: rate limits, a honeypot field and the email confirmation do that job without third-party scripts | a369f2f |
| Reviews: "visited" month on each | "visited 12.2026" on each review | 98d4900 |
| Services in the list without their duration | Durations shown (more than the reference) | – |
| `weekAvailabilities` on every service: all seven days | Weekdays per service | – |
| `analyticsConfig`, `openingHoursDescription`: empty | Nothing to match | – |

Nothing else on the page or in its data was found missing.

## Booking and settings switched on for that salon

| Setting on the reference page | Here |
| --- | --- |
| `onlineBookingDisabled = 0` | "Online booking open" |
| `showPricesPublicly = 1` | "Show prices" |
| `showBookingRules = 1`, `bookingWithdrawalEnabled = 1` | Cancellation policy shown; customers cancel or move online until the deadline |
| `employeeSelection = free` | Choose a team member or "no preference" |
| `sameEmployeeRequired = 0` | A team member per service; they take turns (see above) |
| `OBmaxWeeksIntoFuture = 24`, `OBminMinutesIntoFuture = 30` | "Bookable up to (days ahead)", "minimum notice (minutes)" |
| `enableWaitingListCustomers = 1` | Waiting list for fully booked days |
| `enableOnlineCoupons = 1`; the gift-card page: designs in five themes, amounts 50, 75 and 100 CHF or another amount, a personal message, "Gutschein anzeigen" | Gift vouchers sold online: six designs (gift, flowers, birthday, love, winter, Christmas), the amounts the salon sets or another amount, recipient's name, personal message, a preview before ordering; the voucher page shows the design and can be printed |
| `defaultCouponPurposeType = SINGLE_PURPOSE`, `couponConfig` without a default expiry | Vouchers are for any service of the salon; how long they are valid is a salon setting. How a voucher is booked for VAT is left to the salon's accounting (this system keeps no VAT) |
| `enablePromoCodes = 1`, `isOnlinePromoCodeBookingEnabled` | Promo codes, entered when booking online |
| `enableAbonnements = 1`, `enableOnlineAbonnements = 1` | Packages of sessions ("Abos"), sold online and at the salon |
| `onlinePaymentsEnabled = 1`, prepayments active, optional | "Customers may pay online in advance"; "payment in advance required" for salons that want it |
| `isLoginBeforeAvailabilityCheckRequired = 0` | Free times are shown without signing in |
| WhatsApp enabled | WhatsApp number and button |
| Several languages (de, fr, it, en) | German, French, Italian and English |
| `POSEnabled = 1` | Till in the back office: today's visits, products (with stock) and other items rung up; cash with change, card, TWINT or other, part with a gift voucher; numbered printable receipts; cancelling by managers; the day's takings per payment method for the cash count; CSV download. Also at the counter: visits marked as done (they count for the reports and loyalty points), vouchers and packages sold and redeemed, loyalty rewards given |
| `POSLoyaltiesEnabled = 1` | Loyalty points: points per franc paid for a visit, money off with enough points (online when signed in, or at the counter), balance and history on "My bookings", corrections by managers |
| `preferredPaymentStrategy = CARD_ON_FILE`, fee windows 0/12/24/48/72 hours | "Secure online bookings with a card": the card is saved when booking (nothing charged); fees in % of the price for a missed appointment and for a cancellation after the free-cancellation time (any number of hours), charged by a manager |
| `enableDynamicPricingForServices = 1` (`dynamicPricing` on each variant) | Prices at certain times (weekdays and hours, % more or less) and a price per team member, per service or variant |
| `dynamicServiceDurationEnabled = 1` (`dynamicDuration` on each variant) | Time per team member, per service or variant; free times use each member's own length |
| `employeeTypesEnabled = 1` | Job title per team member, shown on the page, with their own time and price where set |
| `forceOnlinePayment` on each service | "Paid online when booked" per service |
| `weekAvailabilities` on each service (`enableServiceDayRestrictions = 0` there) | "Bookable online on" weekdays per service |
| `cleanupTime` on each service | "Break afterwards (minutes)" |
| `standbyTime` on each service and variant, `considerStandbyTime` | "Standby time (minutes)" and "standby time starts after" per service, own standby time per variant; the salon setting "book others in standby time" lets other bookings use it |
| `preprocessing` on each service | "Preparation beforehand (minutes)": the team member is taken before the customer's time |
| `requiredNumberOfWorkers` on each service | "Team members needed": a booking takes that many team members at once (shown in the calendar and on the booking) |
| `flexibleTimeslotsEnabled` | "Flexible start times": also the time right after a booking and the time ending right before the next one |
| `gapQualityFilter = "all"` | "Free times shown": all, or only those that leave no gap too short for any service |

At that salon standby time, preparation time and flexible start times are
switched off, and every service needs one team member; the defaults here
are the same.

## Checked on a running deployment

On 9 December 2026 the many-salons deployment (`compose.multi.yaml`: Caddy,
the app, the jobs container and PostgreSQL 17) was started from an empty
database with three demo salons, and every feature above was used through
its real pages over `https://`, as a customer, as the salon's owner and as a
staff member. Emails were read from the app's log (no mail server was set
up). Two scripts did this, in one run each on that fresh installation; they
are in `scripts/live/` with a README on how to run them.

**`walkthrough.py`, 67 of 67 checks passed** (first salon):

| Area | What was done and seen |
| --- | --- |
| Salon page | Name, slogan, address; "Neu" badge; buttons (book, gift voucher, special offers, call, WhatsApp, directions, favourite); "Wichtige Informationen" box; category tabs; "ab CHF 120.–" with "1 Std. – 1 Std. 30 Min." and "Auswählen"; two variants with their own price; a service shown as bookable by phone only; about text; opening hours with today marked and open/closed now; phone, website, Instagram, Facebook and map links; gallery picture; team with job titles; review summary with team and ambience stars, stars per level and "would come again"; terms, privacy and imprint pages (200); `?lang=fr` page with hreflang alternates and canonical link; JSON-LD with business and breadcrumbs |
| Booking | Variant chosen, then team member or "no preference", then 33 free times without signing in; booking form with promo, voucher and package code fields and the cancellation policy; booked with promo code WINTER10 (CHF 160 less 10 %); confirmed by the emailed link (a button, POST only); calendar file (`text/calendar`); moved online to another day; cancelled online before the deadline |
| Prices at certain times | The back massage, CHF 70, shown as CHF 84.– on Saturday (+20 %) |
| Waiting list | A fully booked Saturday offers the waiting list; joined it (`/waitlist/sent/`); the entry is listed in the back office |
| Gift vouchers | Six designs and the salon's amounts 50, 75 and 100; preview with name and message; ordered; marked paid by the owner; the voucher page shows design and code; balance check shows the value left |
| Packages (Abos) | Listed with price; ordered; marked paid by the owner; the package page shows the code; a laser booking made online with that code took one session (5 / 6 left) and showed the package deduction |
| Back office (owner) | Calendar, new booking by the team, reports, till, day's takings, promo codes, waiting list, rooms and equipment, products: all 200 |
| Till | Today's visit, a product and part paid with the gift voucher, the rest in cash with change: receipt saved; day's takings per payment method (cash, card, gift voucher); the product's stock went down by one |
| Customer account and loyalty | Signed in by emailed link; "Meine Buchungen" shows the 80 points the paid visit earned |
| Reviews | Written for the paid visit with overall, team and ambience stars; held until the owner published it (the default); then shown as a verified visit with the salon's reply; sorting (newest, best, lowest) and the star filter work |
| Roles | A staff member opens the calendar and the till (200) but not the service settings or team access (403) |

**`settings_check.py`, 13 of 13 checks passed** (second salon). Each check
changes one setting, books what it needs as the team, reads the free times
from the public booking page and puts the setting back:

| Setting | Seen on the booking page |
| --- | --- |
| Online booking open | 36 free times when open, none when closed |
| Show prices | "CHF 65.–" shown, then hidden |
| Bookable up to (days ahead) | Limit 7 days: times in 2 days, none in 12 days |
| Minimum notice | 30 days: none in 12 days; 1 hour: 36 |
| Bookable online on (weekdays) | Monday off: no times on Monday, 35 on Tuesday; back on: times again |
| Break afterwards | Manicure 10:00–10:45 with 30 minutes' break: next time 11:15 (without: 10:45) |
| Preparation beforehand | Gel nails at 14:00 with 15 minutes' preparation: latest manicure before it 13:00 (without: 13:15) |
| Team members needed | A lash tint needing two took Lea and Mia; Mia's other times skip it |
| Rooms and equipment | Laser legs with Lea 11:00–12:00: Mia offered laser armpits only from 12:00, other services at 11:00 |
| Standby time | Gel nails 10:00–11:30 with standby 10:30–11:00: a lash tint at 10:30 offered only with "book others in standby time" on |
| Flexible start times | Lash tint 10:00–10:20 on a 30-minute grid: 10:20 and 09:15 offered only with the setting on |
| Free times shown | Manicure at 10:00: 09:35 (leaving 5 minutes) hidden with "no short gaps", 09:40 kept |
| Time and price per team member | The team step shows Lea "1 Std. 30 Min. · CHF 200.–"; booked: Lea 90 minutes for CHF 200, Mia 75 minutes for CHF 180 |

Not used live, because they need an account with an outside service:
paying online (in advance, required per service, or optional), the card
saved when booking and the fees charged to it (Stripe), and text messages
(SMS gateway). Their code is tested against recorded answers from those
services (for example `test_card_guarantee.py`, `test_dynamic_pricing.py`, `test_modules.py`, `test_abuse_cases.py`).

## How this was checked

The reference page carries its data as JSON in the page source (the salon's
settings and every service). The keys named above were read from that data
on 9 December 2026; "every service" means every one of the salon's 60
services in that data. To check again: open the page, view its source, and search for
the key names. Each feature in the tables above has tests in `tests/`
(for example `test_loyalty.py`, `test_card_guarantee.py`,
`test_dynamic_pricing.py`, `test_scheduling.py`, `test_waitlist.py`, `test_packages.py`,
`test_variants.py`, `test_page_extras.py`, `test_till.py`).
