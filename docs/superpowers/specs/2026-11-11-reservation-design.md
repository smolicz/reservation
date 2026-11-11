# Verein sign-up system: design

Date: 2026-11-11
Status: approved by the owner on 2026-11-11
Working name: `reservation`

Items marked **(call)** were decided by the design author, not by the project owner. Everything else comes from the owner.

## Intent

Small clubs (Vereine) in Urdorf, starting with the Familienzentrum, organise play sessions for children. Sign-up currently happens in WhatsApp: people write "I am coming", and organisers count replies by hand to decide how much stock to prepare. This takes too much organiser time.

The system replaces the counting. An organiser publishes a session and shares its link in WhatsApp. Members sign up through the link with almost no friction, and the organiser sees a reliable headcount.

A second Verein in Urdorf works the same way and should be able to use the same software. The project is open source so that any club can deploy it for itself.

## Goals

- Sign-up without an account, password or profile. A person gives a name and an email address and confirms by clicking a link in an email.
- The organiser sees how many people are coming to each session, so they can prepare stock.
- People can deregister themselves. Deregistering less than 24 hours before the session, or not turning up, is recorded so the club can apply its penalty in person.
- Easy to deploy and maintain by a semi-technical person.
- Open source.
- Modular: profiles and a payment gateway can be added later, by the project or by whoever deploys it, without rewriting the core.

## Non-goals for the first version

- User profiles and member accounts.
- Online payment. The admission fee is paid on arrival.
- Charging or calculating penalties. The club charges the person the next time they see them; the rule mainly works as a deterrent.
- Confirmation by SMS or WhatsApp. **(call)** Email is free and needs no paid provider; phone confirmation can be a later identity module.
- Waitlists. **(call)**
- Automatic reminder emails or any other messages sent on a timer. **(call)** Emails are sent only in direct response to an action: a sign-up, or an organiser changing or cancelling a session.
- One shared service hosting many clubs. **(call)** Each club runs its own installation.

## Anti-goals

The project has failed, even if it works, if any of these is true:

- Signing up takes more effort than writing "I am coming" in WhatsApp plus one click in an email.
- A member has to create or remember a password.
- Deploying or updating it needs a developer.
- Adding payments or profiles later requires restructuring the core.

## People

- **Member:** a parent in the club. Arrives from a link in WhatsApp, usually on a phone. Has no account.
- **Organiser:** a club volunteer. Creates sessions, watches the headcount, records who did not turn up. Logs in with a username and password. **(call)**
- **Deployer:** a semi-technical person who installs and updates the system for one club.

## How it works

### Member

1. Opens the session link. The page shows the title, date, time, place, description, the admission fee as text ("paid on arrival"), and the cancellation rule.
2. Enters a name, an email address, the number of adults and the number of children. **(call: these four fields)**
3. Receives an email with a confirmation link and clicks it. The sign-up now counts towards the headcount.
4. The confirmation page, and the email, contain a personal manage link. Through it the member can deregister or change the numbers.
5. Deregistering more than 24 hours before the session start is free. Deregistering later is still possible but is recorded as late, and the page says so before the member confirms. After the session has started the link is read-only. **(call: late cancellation still allowed, and still reduces the headcount)**

Details **(calls)**:

- A sign-up that is never confirmed does not count. Organisers see it as pending.
- Signing up again with an email already used for that session does not create a second sign-up; it re-sends the manage link.
- Deregistering and changing the numbers are both allowed at any time until the session starts.
- Sign-up closes when the session starts.
- A session may have an optional maximum. Blank means unlimited. The maximum counts adults plus children of confirmed sign-ups. Pending sign-ups hold no places. The check happens at the confirmation click: if the party no longer fits, the confirmation page says the session is full and the sign-up stays unconfirmed. A member can raise their numbers only as far as the remaining places allow. When no places remain, the session page says it is full and hides the form.
- A member who has deregistered can sign up again through their manage link while sign-up is open. Coming back clears the late flag from that deregistration. If they then deregister again inside the cutoff, it is recorded as late again: coming back after a late deregistration does not count as a fresh sign-up.
- A deregistration is recorded as late only if the sign-up was confirmed before the cutoff. Someone who signs up inside the last 24 hours and then deregisters is not flagged.
- There is a public home page listing the club's upcoming sessions.

### Organiser

1. Logs in to the admin area.
2. Creates a session: title, description, place, start and end time, fee text, optional maximum, cancellation cutoff in hours (default 24).
3. Copies the session link into WhatsApp.
4. Sees for each session: total adults and children confirmed, the list of sign-ups, pending ones, and cancellations with a late flag.
5. After the session, marks who did not turn up.
6. Sees a penalty list: late cancellations and no-shows by name and email, across sessions, with a CSV export (semicolon-separated, so it opens correctly in Excel). **(call)** The system does nothing further with it.

Further organiser abilities **(calls)**:

- **Manual sign-ups:** an organiser can add, change and remove sign-ups by hand, for people who still answer in WhatsApp. A manual sign-up needs only a name and numbers; the email is optional. It counts as confirmed immediately, sends no email and has no manage link. It can be marked as a no-show like any other, and it may exceed the maximum.
- **Corrections:** an organiser can clear or set the late flag and the no-show mark on any sign-up. A no-show applies to the whole sign-up, not to part of a party.
- **Changing a session:** if the start time or place changes, every confirmed sign-up with an email is told by email. The cutoff moves with the start time, and late flags already recorded for that session are cleared.
- **Cancelling a session:** a session can be cancelled rather than deleted. Confirmed sign-ups with an email are told by email, the public page shows it as cancelled, and no late or no-show records result from it. A session with sign-ups cannot be deleted, only cancelled.

Each sign-up is a single record with a status and flags, not a history of events.

## Structure

One Django project, split so that the later modules have a place to go. **(call: all of the following)**

- **Core:** sessions, sign-ups, the cancellation rule, headcount, penalty records. Knows nothing about email, payments or profiles directly.
- **Identity:** how a person proves a sign-up is theirs. Built-in: email link. Later: phone, or a profiles module.
- **Notifications:** how messages reach a person. Built-in: email over SMTP.
- **Payments:** what, if anything, must be paid to complete a sign-up. Built-in: "pay on arrival", which requires nothing.

Each of the three pluggable parts is a small Python interface with one built-in implementation, selected in the settings by dotted path, the same way Django selects its own backends. A deployer adds a payment gateway by installing a package that implements the payments interface and naming it in the settings. No plugin marketplace, discovery or runtime loading beyond that.

The interfaces should be kept as small as the built-in defaults need. They exist to keep the core free of email and payment details, not to predict every future module.

## Technology **(calls)**

The owner asked for whatever is easiest to implement and maintain.

- Python and Django. The built-in admin serves as the organiser area; translations, email and migrations are included.
- Server-rendered pages, mobile first, no JavaScript framework.
- SQLite by default, stored on a mounted volume. PostgreSQL through a settings change for larger installations.
- One Docker image. Configuration through environment variables: site address, secret key, SMTP details, sender address, time zone (default Europe/Zurich), default language.
- A sample Docker Compose file with a reverse proxy that handles HTTPS automatically.
- Interface text in German and English, German by default, ready for further translations.
- Licence: MIT.

## Data and privacy **(calls)**

- Stored about a member: name, email, numbers of adults and children, sign-up status and timestamps. Nothing else.
- Manage and confirmation links contain long random tokens that cannot be guessed.
- Personal data of sign-ups is deleted a configurable time after the session (default 12 months) by a command the deployer can schedule.
- The sign-up form has basic protection against automated abuse: a hidden trap field and a limit on requests per address.

## Left to the builder

- Data model details, URL layout and naming.
- Visual design, within: plain, readable, works well on a phone.
- The exact shape of the three interfaces.
- Whether the organiser views are built purely inside the Django admin or as a few custom pages next to it.
- Test approach and tooling.
- The project's public name.

## Deliverables

- The application, with tests.
- Docker image definition and sample Compose file.
- A README that takes a semi-technical person from nothing to a running installation, and explains updating and backing up. The application stays host-neutral; the README includes a worked example for a small Google Cloud VM (e2-micro, Zurich region).
- A short document describing how to write an identity, notification or payment module.
