# Sign-in with Google, Facebook or Apple

Customers sign in with a link sent to their email address. Besides that, the sign-in page and the
last booking step can offer "Continue with Google", "Continue with Facebook" and "Continue with
Apple". A provider is offered only when its keys are set; with none set, nothing changes.

## Setting it up

Each provider needs an app (client) registered by the operator, with the address it sends customers
back to. That address is, for every salon address the platform serves:

```
https://<salon address>/me/login/with/google/back/
https://<salon address>/me/login/with/facebook/back/
https://<salon address>/me/login/with/apple/back/
```

In a one-salon installation that is one address per provider. With many salons, register the
address of each salon that should offer the provider (Google, Facebook and Apple all accept a list).

| Provider | Where | Settings |
|----------|-------|----------|
| Google | Google Cloud console, "OAuth client ID", type "Web application"; scopes `openid email profile` | `SOCIAL_GOOGLE_CLIENT_ID`, `SOCIAL_GOOGLE_CLIENT_SECRET` |
| Facebook | Meta for Developers, "Facebook Login" product; permission `email` | `SOCIAL_FACEBOOK_CLIENT_ID` (app ID), `SOCIAL_FACEBOOK_CLIENT_SECRET` (app secret) |
| Apple | Apple Developer, a "Services ID" with "Sign in with Apple" | `SOCIAL_APPLE_CLIENT_ID` (the Services ID), `SOCIAL_APPLE_CLIENT_SECRET` (see below) |

Apple's client secret is a short JSON Web Token signed with the private key Apple gives you
(algorithm ES256, issuer your Team ID, subject the Services ID, audience `https://appleid.apple.com`,
key ID in the header). Apple accepts one for at most six months; generate a new one before it
runs out, for example with Apple's instructions or any JWT tool, and restart the app.

## How it works

* The start page sets a random `state` in a cookie for this browser only (10 minutes, HttpOnly,
  Secure, SameSite=None so that Apple's form post brings it along) and sends the browser to the
  provider. Google also gets a PKCE challenge, Apple a nonce, both derived from the state.
* Back from the provider, the state must match the cookie. The code is then exchanged directly
  with the provider, at fixed addresses, for the customer's email address and name. Apple's ID
  token comes straight from Apple's token endpoint over TLS; its issuer, audience, expiry and nonce
  are checked (OpenID Connect Core 1.0, section 3.1.3.7).
* Only an address the provider says it verified is used (Google: `email_verified`; Apple:
  `email_verified`; Facebook gives only a confirmed address, or none).
* The browser is sent on with a signed token valid for two minutes, which works only together with
  the same state cookie. That page signs the customer in to this salon only, creating the customer
  record if the address is new, and goes back to the page the sign-in started from (only a page of
  the same salon).

reCAPTCHA is not used: the forms are protected by rate limits per network and per address, a
hidden honeypot field, and the email confirmation of bookings, which keep the page free of
third-party scripts and cookies.
