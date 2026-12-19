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
- **Reward**: `process_pending_rewards` in [[referrals]] runs after a billing webhook and in the daily `billing_reconcile` pass. A referrer who does not pay gets a 30-day Pro grant ([[referral_rewards (table)]], kind `pro_grant`, status `granted`); a referrer who already pays gets a `stripe_credit`: their next monthly invoice free (see "Free invoice for a paying referrer" below). At most 12 rewarded referrals per referrer per 365 days (revoked ones included). One reward per referral (unique key), audit event `referral.rewarded`.
- **Entitlement**: [[entitlements]] resolves live subscription, private test selection, active trial, active referral grant, Free.
- **Free invoice for a paying referrer** ([[referral_credit]]): a Stripe coupon (100 % off, duration once, created once by the owner) is put on the referrer's subscription with a Subscription update `discounts` (existing discounts kept; idempotency key `referral-credit-<reward id>-<attempt>`). It is applied only with `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1` AND `PORTFYL_REFERRAL_COUPON_ID`; otherwise the reward stays `earned`. One credit per subscription at a time (the rest wait as `earned`), deferred while the subscription is cancelling or a plan change is scheduled. If the subscription ends first, the reward becomes the normal 30-day `pro_grant` (`convert_credit_to_grant`). Stripe is never called inside a transaction that holds locks, and a Stripe failure never fails the caller: the daily job retries. What Managed Payments does with such a discount is unverified until the sandbox check in `deploy/cloudrun.md`.
- **Reward status life cycle** (`referral_rewards.status`):
  - `stripe_credit`: `earned` -> `applied` -> `consumed` (only when a Stripe invoice shows the discount); `earned` or `applied` -> `revoked`; `consumed` -> `revoked_late` (kept).
  - `pro_grant`: `granted` -> `revoked` (ends now); `granted` after it ran out -> `revoked_late` (kept).
  - Referral status: `pending` -> `qualified` -> `rewarded`, or `rejected` (silent guard match), or `revoked` (from pending, qualified or rewarded).
- **Revocation** (`revoke_for_referred_workspace` in [[referrals]]): the reward is cancelled at once when the invitee gets the money back: a withdrawal (`POST /api/billing/withdraw`, [[routers.billing]]), deleting the workspace inside the 14 days with a refund ([[account_deletion]], called BEFORE the erasure), or a full refund made in Stripe (detected daily for 16 days, `detect_refunded_invitees`). A pending or qualified referral can never be rewarded later; a running `pro_grant` ends now and stacked grants move forward; an `applied` discount is taken off the subscription again (`settle_revocations`, retried daily); a `consumed` discount is kept, never charged back (`revoked_late`). A revoked referral keeps `rewarded_at`, so it still uses a slot of the 12-per-year cap, and subscribing again earns nothing. An invitee who deletes the workspace AFTER the 14 days without a refund leaves the reward. Audit event `referral.revoked` (outcome `cancelled` or `too_late`) in the referrer's workspace.
- **Daily maintenance** (`referrals.run_maintenance`, from the `billing_reconcile` job in [[billing_sync]]): reward qualified referrals, then `referral_credit.run_credit_maintenance` in this order: refunds made in Stripe -> settle revocations -> sync applied credits (applied -> consumed) -> convert orphaned credits -> apply the next credits; then purge old IP fingerprints. A failing step is logged and does not stop the others. After a webhook, [[billing_sync]] `reward_referrals_after_commit` runs the reward pass and, when something was rewarded, applies the credit right away.
- **Privacy**: the referrer sees only counts (joined, qualified, rewarded), never who joined or who was refunded. `joined` counts everyone (rejected and revoked included, so no number reveals either); `qualified` and `rewarded` exclude revoked referrals.

## Key code
- [[referrals]]: codes, registration, guards, qualification, rewards, revocation, counts.
- [[referral_credit]]: the Stripe side: apply the coupon, sync applied -> consumed, settle revocations, detect refunds made in Stripe, daily credit maintenance.
- [[stripe_client]]: `list_subscription_discounts`, `set_subscription_discounts`, `list_subscription_invoices`, `list_refunds`.
- [[routers.referrals]]: `GET /api/referrals/me`.
- [[routers.auth]]: captures the code at registration.
- [[billing_sync]]: qualification hook, `reward_referrals_after_commit` and the daily reward and credit maintenance.
- [[routers.billing]]: the withdrawal revokes the reward, then settles it after the commit. [[account_deletion]] and [[routers.account]] do the same for a deletion inside the 14 days.
- [[entitlements]]: the referral grant step.
- [[trials]]: shared fingerprint helpers and the broker-match hook.

## Data
- [[referral_codes (table)]], [[referrals (table)]], [[referral_rewards (table)]]: global tables, no RLS (see [[0030_referrals]] for the reasoning), no DELETE grant.
- [[0038_referral_revocation]]: expand-only: statuses `revoked` (referral) and `consumed`, `revoked`, `revoked_late` (reward), plus nullable columns `revoked_at` and, on rewards, `stripe_subscription_id`, `stripe_discount_id`, `apply_attempts`, `consumed_at`, `revoked_at`, `revocation_settled_at`. Apply with the migration Job before deploying.

## Configuration
- `PORTFYL_REFERRALS_ENABLED` (default off), `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED` (default off), `PORTFYL_REFERRAL_COUPON_ID` (the Stripe coupon id), `PORTFYL_REFERRAL_LINK_BASE`. Runbook: "Referral program switches" in [[deploy.cloudrun (md)]].

## Related hubs
- [[Free trial]]
- [[Billing and Stripe]]
- [[Auth and sessions]]
- [[Tenancy and RLS]]
