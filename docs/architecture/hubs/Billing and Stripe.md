---
type: hub
layer: cross
tags: [arch/hub]
generated: false
---
# Billing and Stripe

Billing decides what a cloud workspace is allowed to do and how it pays for it. There are three plans: Free, Investor (EUR 5.99 per month) and Pro (EUR 9.99 per month), monthly only, VAT included. Payments run through **Stripe Managed Payments**, where Stripe (with Link) is the merchant of record, so Portfyl never handles card data or VAT filing. Billing exists only in the cloud edition. The local edition has no billing and gets every feature (see [[Edition boundary]]).

Billing is switched off until `PORTFYL_BILLING_ENABLED=1` is set. While it is off, a no-payment plan switch is mounted so testers can try plans. When billing goes on, that switch is unmounted and its stored choice is ignored.

## How it works
- **Plans and limits** live in [[plans]]: a `PlanTier` (free, investor, pro), the limits for each (portfolios, broker connections, watchlists, alerts, autosync interval) and which capability needs which minimum plan. Positions and transactions are unlimited on every plan.
- **Config** is read from environment variable names by [[billing_config]] (for example `PORTFYL_BILLING_ENABLED`, `PORTFYL_APP_URL`, `PORTFYL_STRIPE_PRICE_INVESTOR`, `PORTFYL_STRIPE_PRICE_PRO`). The Stripe prices themselves live in Stripe, not in code.
- **Checkout**: `POST /api/billing/checkout` in [[routers.billing]] creates a Stripe Customer and a Checkout Session with Managed Payments turned on. Only the workspace owner may call it, and it refuses if a live subscription exists.
- **Consent audit**: Managed Payments checkout cannot show custom text, so the customer ticks the "start now, 14-day withdrawal" consent on [[pages.Pricing]]. The API rejects a checkout without it and writes a `billing.checkout.created` audit event ([[audit]]) with the consent version.
- **Changing plan**: `POST /api/billing/change-plan` books a switch to the other paid plan at the end of the period, with no proration. Cancelling or moving to Free goes through the Customer Portal (`POST /api/billing/portal`).
- **Withdrawal button** (EU 2023/2673): `POST /api/billing/withdraw` in [[routers.billing]]. Owner only, open while the server clock is inside 14 days of the order (`withdrawal_open` in the status payload). It audits `billing.withdrawal.requested` first, refunds every payment in full through Stripe, cancels the subscription now (both steps reuse [[account_deletion]]'s refund and cancel helpers), re-projects the subscription (workspace stays, falls to Free), audits `billing.withdrawal.completed` and e-mails `withdrawal_confirmed`. The checkout consent does not waive the right. Since 2026-12-08 the refund is the full amount paid whatever the consent version (the version is audit-only); see `docs/operations/withdrawal-refund.md`.
- **Cancellation with a reason**: `POST /api/billing/cancel` sets `cancel_at_period_end` (after releasing any booked plan switch) with one optional reason, which goes to Stripe's `cancellation_details` and, as a code only, to the `billing.cancellation.requested` audit event.
- **Downgrade preview**: `GET /api/billing/downgrade-preview?plan=` ([[billing_preview]]) lists the capabilities lost and the portfolios, watchlists, alerts and broker connections that turn read-only (beyond the target limit; they stay visible and deletable).
- **Contract confirmation (Directive 2011/83 art. 8(7), Terms 5.6)**: the first time a subscription turns entitled (new row, or `incomplete` to `active`), `billing_sync.apply_subscription` calls [[billing_notices]] `send_contract_confirmation` BEFORE it changes the row, so the `subscription_confirmed` e-mail (price incl. VAT, renewal and cancelling, the terms version, the withdrawal button and where it is, the model form, the recorded immediate-start request) is with the mail transport before the caller's commit makes paid features visible, on every path (webhook, checkout confirm, reconcile). The once-marker is an audit row `billing.contract_confirmation.sent` (target = Stripe subscription id; no schema change). A failing transport never blocks activation: a `.failed` row is written once and the daily reconcile retries (`retry_failed_contract_confirmations`).
- **Dunning**: when a subscription becomes `past_due`, [[billing_notices]] `notify_past_due_if_needed` e-mails `payment_failed` once per episode (webhook, daily reconcile) to `billing_customers.notice_email` in `notice_lang`, because a webhook session has no user identity under RLS. `subscriptions.past_due_notified_at` is the once-marker and is cleared when the subscription is paid again; the app shows a past-due banner from the same status ([[components.billing (folder)]]). Columns come from [[0032_billing_notice_state]].
- **Webhook**: `POST /api/billing/webhook` checks Stripe's signature and records each event once in [[stripe_events (table)]]. The event only says which subscription changed. [[billing_sync]] then re-fetches the subscription from the Stripe API and writes the result into [[subscriptions (table)]]. A forged or reordered event can therefore never set a status Stripe does not report.
- **Referral hook**: after it writes a subscription, [[billing_sync]] tells [[referrals]] (`mark_qualified_if_paid`) so the first paid period of an invited workspace qualifies its referral; the reward is created afterwards, outside that transaction (see [[Referrals]]).
- **Safety net**: the daily `billing_reconcile` job (`POST /api/internal/jobs/billing_reconcile`, see [[routers.internal_jobs]] and [[Jobs and Cloud Scheduler]]) re-reads every customer's subscriptions to catch lost webhooks. A failed renewal keeps paid features on for a 14-day grace period.
- **Deciding the plan**: [[entitlements]] `resolve_entitlements` picks the effective plan in this order: live subscription, then the private test selection (only while billing is off), then an active free trial, then an active referral grant (see [[Referrals]]), then Free. It also enforces limits and per-capability access on every request.
- **Referral program (built, off by default)**: switched by `PORTFYL_REFERRALS_ENABLED` (default `0`) and applied only once `PORTFYL_BILLING_ENABLED=1`. An invited user gets the normal 10-day trial ([[Free trial]]); the referral code only assigns the referrer. When [[billing_sync]] sees the invited workspace's subscription pay its **first invoice**, the referral is marked qualified and the referrer earns **1 month of Pro**. This is a Portfyl-owned entitlement grant, like the trial, not a Stripe coupon, so it works through `resolve_entitlements` and needs no Stripe object. Limit: 12 rewarded referrals per referrer per year. The referrer sees counts only. The three referral tables are global (no row-level security, like the trial guard tables) and hold user IDs only; that treatment is **to be confirmed by the security review** (see [[security/tenant-isolation-matrix]]). The full flow is in [[Referrals]].
- **Referrer who already pays**: a live subscription wins, so a Pro grant adds nothing for them. The owner wants a Stripe credit for that case, but Stripe's Managed Payments documentation neither confirms nor rules out a customer credit balance or a discount on a subscription (checked 2026-11-29), so it must first be tested in the sandbox. For now such a reward is only recorded as earned (`stripe_credit` / `earned`) and not applied on Stripe. The switch `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED` (default `0`) has no implementation.
- **Test switch**: [[routers.test_plans]] (`/api/test-plans`) stores a plan choice in the workspace settings. It is mounted only when billing is off (see the bottom of [[main]]).
- **Frontend**: [[pages.Pricing]] shows plans and prices ([[lib.planPrices]]) and calls billing or test-plans. [[lib.billingStatusQuery]] reads `/api/billing/status`, and [[components.UpgradePrompt]] is shown when a feature needs a higher plan.
- **Billing alerts.** `deploy/monitoring-policies.json` has two policies for this area: "Portfyl billing sync quarantined" (the billing error log keys) and "Stripe webhook rejected" (`/api/billing/webhook` with status 400 or more). They must be applied to Cloud Monitoring before `PORTFYL_BILLING_ENABLED=1`; see the Stripe Managed Payments section of `deploy/cloudrun.md`.

## Key code
- [[routers.billing]]: checkout, confirm, change-plan, portal, status and the signed webhook.
- [[billing_sync]]: turns a fetched Stripe subscription into local rows; owns the daily reconcile pass and the grace period.
- [[billing_notices]]: dunning and withdrawal e-mail helpers (best effort).
- [[billing_preview]]: what a downgrade makes read-only.
- [[billing_config]]: reads billing settings from the environment and checks they are valid.
- [[stripe_client]]: thin Stripe REST client and webhook signature check.
- [[entitlements]]: the single place that decides plan, capabilities and limits.
- [[plans]]: plan tiers, limits and minimum plan per capability.
- [[routers.test_plans]]: no-payment plan switch used while billing is off.
- [[trials]]: the free Pro trial that sits between a subscription and Free (see [[Free trial]]).
- [[pages.Pricing]]: pricing page with the consent checkbox.
- [[lib.planPrices]]: price display on the frontend.
- [[lib.billingStatusQuery]]: shared query for billing status.
- [[components.UpgradePrompt]]: upsell shown for locked features.
- [[components.billing (folder)]]: trial banner and entitlement refresh helpers.

## Data
- [[subscriptions (table)]]: local copy of the Stripe subscription (Stripe stays the source of truth).
- [[billing_customers (table)]]: one Stripe Customer per workspace.
- [[stripe_events (table)]]: global receipt log used to ignore duplicate webhooks.
- [[usage_counters (table)]] and [[usage_reservations (table)]]: usage tracking used by limits.
- [[0010_billing_entitlements]]: first billing, trial and usage tables.
- [[0025_stripe_billing]]: Stripe Managed Payments state.
- [[0032_billing_notice_state]]: `notice_email`, `notice_lang` and `past_due_notified_at` for the dunning e-mail.

## Related hubs
- [[Free trial]]
- [[Referrals]]
- [[Edition boundary]]
- [[Tenancy and RLS]]
- [[Jobs and Cloud Scheduler]]
- [[Secrets and security]]
- [[Emails]]
- [[Deploy and operations]]

## Docs
- [[superpowers/plans/2026-09-01-portfyl-saas-monetization]]: product spec, pricing and rollout for the whole SaaS conversion.
- [[superpowers/specs/2026-09-05-portfyl-plans-without-payments-design]]: its design spec.
- [[superpowers/plans/2026-09-11-portfyl-revenue-launch-closing-plan]]: what is left before payments go live.
- [[operations/billing-verification-2026-09-05]]: billing verification record.
- [[research/mor-platforms-eu-2026-09-05/report-source]]: merchant-of-record research behind choosing Managed Payments.
- [[deploy.cloudrun (md)]]: runbook section "Stripe Managed Payments" and "Referral program switches".
- [[superpowers/plans/2026-11-28-portfyl-growth-channels]]: section G5, the referral program and decision D1.
- [[legal/poznamky-pro-pravnika]]: point 11, referral program questions for the lawyer.
