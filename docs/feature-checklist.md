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
| `enableOnlineCoupons = 1` | Gift vouchers sold online |
| `enablePromoCodes = 1` | Promo codes |
| `enableAbonnements = 1`, `enableOnlineAbonnements = 1` | Packages of sessions ("Abos"), sold online and at the salon |
| `onlinePaymentsEnabled = 1`, prepayments active, optional | "Customers may pay online in advance"; "payment in advance required" for salons that want it |
| `isLoginBeforeAvailabilityCheckRequired = 0` | Free times are shown without signing in |
| WhatsApp enabled | WhatsApp number and button |
| Several languages (de, fr, it, en) | German, French, Italian and English |

## Not built, and why

| On the reference | Reason |
| --- | --- |
| `POSLoyaltiesEnabled` (loyalty points at the till) | A till (point-of-sale) feature; it does not appear on the salon page |
| Card kept on file for no-show fees (`preferredPaymentStrategy = CARD_ON_FILE`) | No fees are set for that salon (`revenueProtection = 0`, all fee windows 0); customers pay in advance or at the salon instead |
| Dynamic pricing and duration, standby times, weekday restrictions | Switched off or unused by that salon's services |
