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
| Footer: AGB, Datenschutz, Impressum | Terms, privacy policy and imprint pages (salon's own text or a default) |
| `?lang=de` in the address, language alternates, canonical | Same: `?lang=`, hreflang alternates, canonical link |
| schema.org data: business, breadcrumbs | Business (type from the kind of business), address, geo, hours, rating, breadcrumbs (platform › place › salon in multi mode) |

## Booking and settings switched on for that salon

| Setting on the reference page | Here |
| --- | --- |
| `onlineBookingDisabled = 0` | "Online booking open" |
| `showPricesPublicly = 1` | "Show prices" |
| `showBookingRules = 1`, `bookingWithdrawalEnabled = 1` | Cancellation policy shown; customers cancel or move online until the deadline |
| `employeeSelection = free` | Choose a team member or "no preference" |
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

## How this was checked

The reference page carries its data as JSON in the page source (the salon's
settings and every service). The keys named above were read from that data
on 9 December 2026; "every service" means every one of the salon's 60
services in that data. To check again: open the page, view its source, and search for
the key names. Each feature in the tables above has tests in `tests/`
(for example `test_loyalty.py`, `test_card_guarantee.py`,
`test_dynamic_pricing.py`, `test_scheduling.py`, `test_waitlist.py`, `test_packages.py`,
`test_variants.py`, `test_page_extras.py`, `test_till.py`).
