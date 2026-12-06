---
type: hub
layer: cross
tags: [arch/hub]
generated: false
---
# Referrals

The referral program lets a user invite friends with a personal link (`https://portfyl.com/?ref=<code>`). The invited person gets the ordinary free trial and nothing else changes for them; the code only says who invited them. When the invited workspace first pays an invoice, the person who invited them earns one reward. It exists only in the cloud edition and is off until `PORTFYL_REFERRALS_ENABLED=1` is set. While it is off nothing is stored or rewarded and `GET /api/referrals/me` answers `{"enabled": false}`.

## How it works
- **Code**: opaque, derived with an HMAC from the user id (`code_for_user` in [[referrals]]), so it contains neither the e-mail nor the user id. Only a keyed hash is stored ([[referral_codes (table)]]). The key is the trial fingerprint key (`PORTFYL_TRIAL_FINGERPRINT_KEY`), so the program stays off when that key is missing. The code is created on the first `GET /api/referrals/me` ([[routers.referrals]]).
- **Capture**: `/auth/session` ([[routers.auth]]) accepts an optional `referral_code` and uses it only when that exchange creates the account. A wrong, unknown or malformed code is ignored without any visible difference; it is never put in a cookie.
- **Browser side** ([[lib.referral]]): the visitor's code is kept only in page memory, never in localStorage, sessionStorage or a cookie (ePrivacy art. 5(3); legal review 2026-12-06). It rides the cross-origin `/register?ref=` link at click time and reaches `/auth/session` from [[auth.AuthProvider]]. A full reload or the e-mail verification link loses it, so that sign-up is not attributed.
- **Abuse guards** reuse the [[Free trial]] fingerprints: the same canonical e-mail, the same client IP (as the referrer or as another invitee of the same referrer within 30 days), or a broker account or history first seen in the referrer's workspace (`record_broker_marks` in [[trials]] calls `reject_on_broker_match`). Such a referral is stored as `rejected` and nobody is told.
- **Qualification**: [[billing_sync]] calls `mark_qualified_if_paid` after it writes a subscription; the first time the status is `active` the referral becomes `qualified` (audit event `referral.qualified`).
- **Reward**: `process_pending_rewards` in [[referrals]] runs after a billing webhook and in the daily `billing_reconcile` pass. A referrer who does not pay gets a 30-day Pro grant ([[referral_rewards (table)]], kind `pro_grant`); a referrer who already pays only gets a `stripe_credit` recorded as `earned`, because applying it to Stripe is not implemented (`PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED`, default off). At most 12 rewarded referrals per referrer per 365 days. One reward per referral (unique key), audit event `referral.rewarded`.
- **Entitlement**: [[entitlements]] resolves live subscription, private test selection, active trial, active referral grant, Free.
- **Privacy**: the referrer sees only counts (joined, qualified, rewarded), never who joined; rejected referrals are counted in `joined` like any other and never shown separately.

## Key code
- [[referrals]]: codes, registration, guards, qualification, rewards, counts.
- [[routers.referrals]]: `GET /api/referrals/me`.
- [[routers.auth]]: captures the code at registration.
- [[billing_sync]]: qualification hook and the daily reward pass.
- [[entitlements]]: the referral grant step.
- [[trials]]: shared fingerprint helpers and the broker-match hook.

## Data
- [[referral_codes (table)]], [[referrals (table)]], [[referral_rewards (table)]]: global tables, no RLS (see [[0030_referrals]] for the reasoning), no DELETE grant.

## Related hubs
- [[Free trial]]
- [[Billing and Stripe]]
- [[Auth and sessions]]
- [[Tenancy and RLS]]
