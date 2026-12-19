# Portfyl Privacy and Cookie Policy

> **DRAFT – DO NOT PUBLISH.** Items marked `[[TODO]]` must be filled in and
> the text reviewed by a Czech lawyer. Technical source:
> [../compliance/data-processing-inventory.md](../compliance/data-processing-inventory.md);
> open points: [poznamky-pro-pravnika.md](poznamky-pro-pravnika.md). This
> English version mirrors
> [zasady-ochrany-osobnich-udaju-cs.md](zasady-ochrany-osobnich-udaju-cs.md).

Effective from: `[[TODO: publication date]]` \
Text last updated: 19 December 2026 \
Version: 0.3 (draft)

This policy explains what personal data the Portfyl service processes, why,
for how long, who receives it and what rights you have. It follows
Regulation (EU) 2016/679 (GDPR), Czech Act No. 110/2019 Coll. and, for
cookies and browser storage, Section 89(3) of Czech Act No. 127/2005 Coll. on
Electronic Communications.

## 1. Controller and contact

**Jakub Zoubek**, Company ID (IČO) 67772366, registered business address
Brusinková 1983, 252 28 Černošice, Czech Republic ("**we**", "**us**").

For anything related to personal data, contact **support@portfyl.com**. We
have not appointed a Data Protection Officer because we are not required to.
`[[LAWYER: confirm]]`

## 2. What data we process

| Category | Examples | Source |
|---|---|---|
| **Account data** | e-mail, name (if you sign in with Google), internal account ID, e-mail verification date | you at registration, or Google if you sign in with Google |
| **Portfolio data** | portfolio names, transactions, tickers, quantities, prices, currencies, dates, cash, dividends, options, notes | you (manual entry, file import) or your broker if you connect it |
| **Broker and service connections** | encrypted API keys, sync status, a pseudonymised (keyed) fingerprint of your broker account number, encrypted Discord webhook URL | you |
| **Broker requests** | brokers you ask us to support (the name you typed), linked to your account | you |
| **Subscription data** | plan, status and end of the paid period, a flag that the subscription is cancelled at period end, a scheduled plan change if any, customer, subscription and price identifiers at the Payment Partner; technical records of notices from Stripe (only the event identifier and type and the related object, no name or e-mail) | the Payment Partner; **we never receive your card number** and we do not store payment receipts ourselves |
| **Technical and security data** | IP address, browser type, hashed session tokens, last sign-in time, security records (audit log), feature usage counts | automatically when you use the Service |
| **Signed-in devices** | for each signed-in session: the browser and operating-system type (from the browser's user-agent text), the country (derived by Cloudflare from your IP address; **the IP address itself is not stored with the session**), and the creation and last-use time. Used only to show you your signed-in devices in Settings and to warn you by e-mail about a sign-in from a device or country we have not seen for your account | automatically when you sign in |
| **Trial abuse-prevention records** | keyed hashes (HMAC-SHA256 with a secret key) of your canonical e-mail address (lower-case, without a `+tag`, Gmail dots folded), of your IP address (IPv6 reduced to its /64), of your broker account numbers and of the identifiers of your 5 oldest imported transactions; a marker that a trial was withheld. The raw values are not stored; because we hold the key, these are **pseudonymised personal data** | derived by us at registration and when you import or sync broker data |
| **Referral program** (draft; the program is off until we switch it on; see Section 4a of the terms) | your personal referral code (a random string, not derived from your e-mail or name); the referral code from the link through which you register; the link between the referrer and the invited user (internal account identifiers); the status of the referral and the recorded reward. The referrer sees only summary counts, never the identity of the invited users; the invited user does not learn who referred them. `[[LAWYER: this new category is an unreviewed draft; see notes, point 11.]]` | created by us; we take the referral code from the link at registration |
| **Record of acceptance of the terms** | confirmation that you are at least 18, the versions of the terms and of this policy that were shown at registration, the time and the way you registered (by e-mail or with Google); before your e-mail is verified the record is kept under your Firebase identifier (unfinished registration, see Section 6). A narrow copy of this record (without the e-mail, under a pseudonymous identifier) and the records of withdrawal and refund **survive the deletion of your account** as evidence records (see Section 6) | created by our server at registration, withdrawal and refund |
| **Closed-beta invitations** | the invited person's e-mail address, the invitation status (invited, accepted, revoked) and the times of creation, acceptance and expiry | created by us when someone is invited to the closed beta |
| **Support communication** | the content of e-mails you send us | you |
| **Analytics (consent only)** | pseudonymous app-usage events – after sign-in we link them to an internal account identifier, not to your e-mail or name; see Section 8 | automatically, only if you consent |

We do not process special categories of data (such as health data) and we do
not ask for national ID numbers or identity documents.

### Children

The Service is intended only for people aged **at least 18**. This is a
condition of the contract, which you confirm by ticking a box at registration.
We do not knowingly process personal data of people under 18. If we learn that
an account belongs to a person under 18, we will delete it. If you believe an
account was created by a person under 18, write to us at support@portfyl.com.

The main processing is based on contract (Art. 6(1)(b) GDPR), not on consent.
The 18+ limit therefore does not stem from Art. 8 GDPR or Section 7 of Czech
Act No. 110/2019 Coll. (the age from which a child can itself give consent in
relation to information society services); it is a contractual condition of
using the Service.

**Providing data.** An e-mail address is required to create an account –
without it we cannot provide the Service. Portfolio data, broker connections
and Discord are optional; without them only the related features are
unavailable. Consent to analytics is entirely voluntary and has no effect on
how the Service works.

## 3. Why we process data and on what legal basis

| Purpose | Legal basis (Art. 6 GDPR) |
|---|---|
| Creating and managing your account and providing the Service (calculations, imports, broker sync, notifications) | **performance of a contract** – Art. 6(1)(b) |
| Managing your subscription and communicating about it; receiving and processing Stripe's notices about payments and subscriptions | **performance of a contract** – Art. 6(1)(b) |
| Proving that at registration you confirmed you are at least 18 and accepted the terms, that this policy was made available to you, and that you withdrew from the contract or were refunded; we keep this evidence record in a narrow form after the account is deleted (Section 6) | **legitimate interest** in proving that the contract was concluded and the information duty was met and in defending legal claims – Art. 6(1)(f); against an erasure request the exemption in Art. 17(3)(e) GDPR (establishment, exercise or defence of legal claims) applies |
| Sending transactional e-mails about your account: e-mail verification, password reset, a notice that your password changed and a notice that your account was deleted (sent through our supplier Brevo, see Section 4) | **performance of a contract** – Art. 6(1)(b) |
| Sending a security e-mail when you sign in from a new device or country (it contains the device type, the country and the time of the sign-in; sent through our supplier Brevo, see Section 4) | **legitimate interest** in securing your account – Art. 6(1)(f) |
| Keeping a record of invited e-mail addresses and controlling access to the closed beta | **legitimate interest** in controlling access to the closed beta – Art. 6(1)(f) |
| Securing the Service, preventing abuse, protecting the separation of users' data, handling incidents, error records | **legitimate interest** in secure operation – Art. 6(1)(f) |
| Offering one free trial per person (recognising that the same mailbox, network, broker account or transaction history already had one) | **legitimate interest** in protecting the free trial from abuse – Art. 6(1)(f) We have documented a balancing test and will give you a summary on request. We treat the keyed hashes as pseudonymised personal data (we hold both the key and the e-mail). `[[LAWYER: verify the balancing test]]` |
| Running the referral program: assigning the referrer, the arising and recording of the reward, summary counts for the referrer | **performance of a contract** (terms, Section 4a) – Art. 6(1)(b) `[[LAWYER: verify the legal basis, especially towards the invited user, who does not use the program actively]]` |
| Checking the referral program for abuse (referring yourself, duplicate accounts); we use keyed hashes as for the trial | **legitimate interest** in protecting the program from abuse – Art. 6(1)(f) `[[LAWYER: extend the balancing test to this purpose; VERIFY from the W3-a1 report whether any new hashes are stored]]` |
| Handling complaints, questions and requests to exercise your rights | **contract** / **legal obligation** – Art. 6(1)(b) and (c) |
| Meeting tax and accounting obligations (to the extent the law requires us to keep records of payments received) | **legal obligation** – Art. 6(1)(c) |
| Protecting our legal claims | **legitimate interest** – Art. 6(1)(f) |
| App-usage analytics | **consent** – Art. 6(1)(a); you can withdraw it at any time |

The transactional e-mails above serve only to operate and secure your account;
they are not marketing. We do not send marketing e-mails. If we ever want to,
we will ask for your consent first.

**Automated decision-making (Art. 22 GDPR).** Whether you get a free trial is
decided automatically by a computer, without human involvement. At
registration, and when you import or connect a broker, it compares the keyed
hashes of your e-mail address, IP address, broker account number and
transaction history (Section 2) with the hashes we already hold. If the same
mailbox, network, broker account or transaction history already took part in a
free trial, the trial is not granted. We do not publish the exact thresholds,
so that they cannot easily be circumvented. The same applies to the referral
program: whether a referral is recognised is decided automatically by
comparing hashes; a referral that is not recognised is counted for the
referrer as "did not meet the conditions", without giving a reason and
without the identity of the invited user.

*Consequences for you:* If a trial is not granted, the Service stays available
to you on the Free plan and you can buy a paid plan at any time. If a referral
is not recognised, the referrer receives no reward for it; the account of the
referrer and of the invited user stays fully usable.

*Your rights:* You have the right to **human review**, to **express your point
of view** and to **contest** such a decision. Write to **support@portfyl.com**;
a person will assess the case and we will tell you the result within 1 month.
If it was a mistake (for example a shared network), we will correct the result.
`[[LAWYER: verify whether this can rest on Art. 22(2)(a) GDPR (necessary for the contract on the free trial) with the safeguards of Art. 22(3), or whether it falls short of the effects in Art. 22(1); see DirectCase, answer 5.3]]`

## 4. Who receives your data

We do not sell data. We share it only with suppliers that help us run the
Service (**processors**), to the extent needed for their task and under a
data processing agreement:

| Supplier | Role | Where data is processed |
|---|---|---|
| Google Cloud (Google Cloud EMEA Ltd. / Google LLC) | application hosting (Cloud Run), encryption keys (KMS), application secrets (Secret Manager), operational logs (Cloud Run logs, kept 30 days and stored by Google), scheduled jobs | application: EU – Belgium (`europe-west1`); encryption keys: EU – Frankfurt (`europe-west3`); operational logs: region `[[DECIDE: EU region for logs; today the default global location, either move to an EU region or state it openly]]`; application secrets: region `[[DECIDE: EU region for Secret Manager; today automatic (global) replication]]`; support may access from the US |
| Google Firebase Authentication | registration, sign-in, e-mail verification, Google sign-in (e-mail, account identifier, password hash, name from the Google account) | **US only** (Firebase Authentication processes data exclusively in the United States); the transfer relies on the EU-U.S. Data Privacy Framework (Google LLC) and, as a fallback, on Standard Contractual Clauses (Section 5) |
| Neon, LLC (a Databricks, Inc. company) | database (PostgreSQL) and backups (continuous backup with point-in-time recovery, PITR; the history is currently set to 6 hours and never exceeds 7 days, see Section 6) `[[VERIFY: name of the Neon plan the database runs on; the length of the PITR history depends on the plan]]` | EU – Frankfurt (AWS `eu-central-1`; region verified in the Neon console on 2026-12-06); data is not stored in the US and can reach the US only through access by the supplier's support or its parent company |
| Cloudflare, Inc. | **processor** for DNS, delivery through Cloudflare's network (CDN), encrypted connections (TLS) and attack protection. The bot check when a new account is created (Turnstile) is described separately in Section 8 `[[VERIFY: read the current data processing agreement (DPA) and the Turnstile terms, store the version]]` | global network |
| PostHog Inc. (PostHog Cloud EU) | usage analytics – **only with your consent** | EU – Frankfurt |
| Functional Software, Inc. (Sentry) | server error tracking: when the application fails, Sentry receives a technical description of the error (error type and message, stack trace, request URL and method, browser type, application version and time). We do not send it your IP address, cookies, the request body, your name or e-mail, and we strip access keys and passwords from error messages beforehand. We remove the portfolio identifier from request URLs and from the event trail recorded before an error | EU – Germany (Frankfurt), Sentry's EU data region |
| **Brevo SAS** (Paris, France; registered office 9-17 rue Salneuve, 75017 Paris; registered in the Paris Trade and Companies Register under number 498 019 298) `[[VERIFY: contracting entity and registered office against the Brevo account and invoicing]]` | sending transactional e-mails from your account (e-mail verification, password reset, password-changed notice, account-deletion notice, and a security e-mail about a sign-in from a new device or country, which contains the device type, the country and the time of the sign-in). Brevo receives the recipient's e-mail address and the content of the message (including a link and the date and time of the event); links in the e-mails go through Brevo's tracking domain. If sending through the Brevo API fails, the verification or reset e-mail is sent by Firebase Authentication, which also goes through Brevo | EU – France (OVH) and Belgium (Google Cloud); Brevo's sub-processors in the US (Brevo, Inc.), India and Germany; the data processing agreement (DPA) is part of Brevo's terms and comes into being when they are accepted `[[VERIFY: list of sub-processors, store the version of the DPA and verify transfers outside the EEA]]` |

**Independent controllers** – these process data under their own policies:

- **Payment Partner** – Sold through Link, LLC, a Stripe group company trading
  under the Link brand (Stripe Managed Payments) `[[TODO: address of Sold
  through Link, LLC]]` – accepts payments as *merchant of record* and payment
  partner (the seller is the Operator, not the Payment Partner), issues
  receipts for the payment, handles tax and deals with payment questions,
  refunds and subscription management on link.com. For the transfer to the US see Section 5. **We send the Payment Partner (Stripe)**, when a payment is
  started, the e-mail address of your account, the identifier of your
  workspace in Portfyl (a random UUID we use to match the payment to your
  account) and the plan you chose. You enter your card details directly with
  the Payment Partner and we never receive them.
- **Google** – provider of sign-in with a Google account (only if you use or
  merely display that option). Google's sign-in script is loaded only after you
  click the "Continue with Google" button (and, in the dialog for deleting a
  workspace, after you click "Confirm with Google"), so **Google may receive
  your IP address and technical browser data only once you click the button**
  Hovering over or focusing the button does not load
  the script. After you click and
  choose an account, Google processes data under its own policies as an
  independent controller; Portfyl receives from it (through Firebase) the
  verified e-mail and name of the Google account. Google gets no access to
  your data in Portfyl or to other services.
- **Your broker** (e.g. Trading 212, Interactive Brokers, eToro) – only if you
  connect it; we send it your API credentials and receive your account data.
- **Discord** – only if you set up Discord notifications.
- **Polymarket** – today the Service has no Polymarket interface, so we send
  it nothing. When we add one, we will pass it the address of your wallet (a
  public blockchain identifier) only with your explicit consent, because
  Polymarket is not on the EU-U.S. Data Privacy Framework list.
- **Market and instrument data providers** (e.g. Yahoo Finance, SEC EDGAR,
  Alpha Vantage, Shibui Finance and OpenFIGI, which converts an ISIN and
  exchange into a ticker) – receive only tickers, ISINs or exchange
  identifiers and date ranges; we do not send them your name, e-mail, account
  identifier, quantities or prices, so we pass on nothing that identifies you
  directly and no portfolio contents. They see only the IP address of our
  server, not yours.

We may also disclose data to public authorities where the law requires it.

## 5. Transfers outside the EU

Some suppliers (Google, Cloudflare, Neon, PostHog, Sentry) are US companies or
provide support from outside the EU. Neon stores our data in Frankfurt; it can
reach the US only through access by the supplier's support or its parent
company. **Google Firebase Authentication
processes sign-in data (e-mail, account identifier, password hash) exclusively
in the United States**, so every registration and sign-in is a transfer to the
US. For each recipient, this is the legal basis of the transfer:

| Recipient | Legal basis of the transfer |
|---|---|
| Google LLC (Firebase Authentication, Google Cloud; Google as an independent controller at sign-in) | the European Commission's adequacy decision under the **EU-U.S. Data Privacy Framework** (Google LLC is certified); as a fallback the **Standard Contractual Clauses** in the data processing agreement `[[VERIFY: extract from the DPF list and acceptance of the clauses in the console, CHECK.md 5.9]]` |
| Cloudflare, Inc. | Data Privacy Framework (Cloudflare, Inc. is certified); as a fallback the Standard Contractual Clauses `[[VERIFY: CHECK.md 5.9]]` |
| Databricks, Inc. and Neon, LLC (database) | Data Privacy Framework (Databricks, Inc. is certified); Standard Contractual Clauses in the data processing agreement `[[VERIFY: whether the certification covers Neon, LLC, and acceptance of the clauses, CHECK.md 5.9]]`. The data is in Frankfurt and can reach the US only through support access |
| PostHog Inc. (only with consent; currently off) | Data Privacy Framework (PostHog Inc. is certified); Standard Contractual Clauses (module 2) in the data processing agreement `[[VERIFY: sign the data processing agreement before switching it on, CHECK.md 5.9]]` |
| Functional Software, Inc. (Sentry) | Data Privacy Framework (Functional Software, Inc. is certified) `[[VERIFY: Standard Contractual Clauses in the data processing agreement, CHECK.md 5.9]]` |
| Brevo SAS and its sub-processors | Brevo SAS is a French company. Sub-processor in the US (Brevo, Inc.): Data Privacy Framework; sub-processors in India: Standard Contractual Clauses `[[VERIFY: current list of sub-processors and version of the data processing agreement, CHECK.md 5.9]]` |
| Stripe, LLC | Data Privacy Framework (Stripe, LLC is certified); as a fallback the Standard Contractual Clauses `[[VERIFY: CHECK.md 5.9]]` |
| Sold through Link, LLC (Link, the Payment Partner) | `[[VERIFY: not on the Data Privacy Framework list under this name; find out whether the transfer is covered by Stripe's Standard Contractual Clauses or by another basis; ask Stripe support, CHECK.md 5.8 and 5.9]]` |
| Polymarket (once there is an interface, see Section 4) | explicit consent to the transfer under Art. 49(1)(a) GDPR, obtained before the first transfer |

The General Court's judgment T-553/23 (Latombe) of 3 September 2025 upheld the
Data Privacy Framework (it dismissed the action). An appeal, C-703/25 P, is
pending and not yet decided. That is why we keep the Standard Contractual
Clauses as a fallback. We will provide a copy of the Standard Contractual
Clauses on request at support@portfyl.com; the list of EU-U.S. Data Privacy
Framework certified companies is at https://www.dataprivacyframework.gov.

## 6. How long we keep data

| Data | Retention |
|---|---|
| Account, portfolios and all in-app data | while your account exists; for deletion requests see below |
| Database backups | the backups used to recover the database (Neon, continuous backup with point-in-time recovery, PITR) keep deleted data for at most 7 days, after which it is irreversibly overwritten; the recovery history is currently set to 6 hours `[[VERIFY: Neon plan; on a plan with a longer history it must first be set manually to 7 days or less]]`. If we ever restore the database from a backup, accounts deleted after the restore point are erased again before it goes live. |
| Erasure record | only random identifiers and the time of erasure and, until we have deleted your customer record at Stripe, also your Stripe customer identifier; 30 days, longer only until the record at Stripe is deleted; it lets us repeat the erasure after a restore from a backup and prove it |
| Operational logs | 30 days, stored in the EU `[[DECIDE: applies only after the logs are moved to an EU region, see Section 4]]`; they contain no portfolio content or passwords |
| Error reports (Sentry) | 90 days, then Sentry deletes them automatically `[[TODO: verify the retention of the Sentry plan]]` |
| Session records (including the browser, system and country shown in your device list) | a session ends after 30 days, or after 14 days without use, or when you sign out; the record is then deleted after 30 days |
| Record of acceptance of the terms (in the workspace) | while your account exists; deleted with it; a narrow copy of it survives account deletion as an evidence record (row below) |
| Unfinished registration | a record of acceptance of the terms created before your e-mail is verified is removed after 14 days at the latest. A Firebase sign-in account that was neither verified nor completed is removed automatically after 14 days `[[VERIFY: the automatic clean-up is not yet switched on in production (dry run first); confirm it in production before publication, CHECK.md]]` |
| Evidence records: acceptance of the terms, confirmation of age 18+, versions of the terms and of this policy, withdrawal from the contract and refund (time, way, amount and currency) | **survive account deletion.** We keep them separately from the in-app data, without the e-mail, under a pseudonymous identifier (a keyed hash of the account identifier) and with restricted access. **3 years** from the end of the contract or the deletion of the account (for the record of withdrawal and refund, from its creation) if the account paid or withdrew with a refund; **1 year** from the deletion of the account for accounts that never paid. The period does not run from the creation of the record of acceptance of the terms. We keep them to prove the conclusion of the contract, the information given, your age and the withdrawal in a possible dispute (Art. 6(1)(f) and Art. 17(3)(e) GDPR) |
| Request rate-limit counters (a keyed digest, not the IP address itself) | until the relevant time window ends (minutes); expired records are removed hourly |
| Feature-usage records (plan-limit reservations) | 90 days after they are completed or released; at the latest when your account is deleted |
| Notification delivery records (e.g. to Discord) | sent or finally failed records 90 days; at the latest when your account is deleted |
| Dividend-notification records (so a notice is not sent twice) | 400 days; at the latest when your account is deleted |
| Temporary Trading 212 import data (raw trade and dividend records needed to complete and review an import) | 14 days after the sync completes, fails or is cancelled; older records awaiting review 90 days; the latest record awaiting review for each connection stays while your account exists; at the latest when your account is deleted |
| Transactional e-mails (Brevo) | we do not store copies of sent e-mails; Brevo's retention of delivery records `[[VERIFY: retention at Brevo]]` |
| Security records (audit log) | while your account exists; deleted with it |
| Broker requests (the broker names you ask us to support) | while your account exists; deleted together with your account |
| Closed-beta invitations (e-mail address, status and times of the invitation) | not part of the workspace; we delete the e-mail address 30 days after the invitation expires or is revoked; an accepted invitation is kept while you have an account (during the closed beta it is what lets you sign in) and is deleted immediately when your account is deleted. When the closed beta ends, that is when public registration opens, we delete all invitation records, including accepted ones |
| Trial records: hashes of e-mail address and broker data | 90 days **from the creation of the hash**. Deleting the account does not restart the period: a hash that already exists is deleted when its original 90 days end. The hash stays after account deletion until the end of that period so the same person cannot repeat the trial |
| Trial record: hash of the IP address | 30 days **from the creation of the hash** (for IPv6 a hash of the first 64 bits, for IPv4 of the whole address). During that time it also limits the number of trials from one IP address: at most 5 trials are granted from one IP address in 30 days |
| Trial record of the workspace (start, end, reason, withheld marker) | deleted with the account |
| Referral program records (code, link between referrer and invited user, referral status, reward) | `[[TODO: retention and what happens when the referrer's or the invited user's account is deleted; to be filled in from the W3-a1 report and the RLS decision]]` |
| Support communication | 1 year after resolution. **A longer period of 3 years after resolution** applies to complaints, withdrawals from the contract, grievances and requests under the GDPR (for example objections), to the extent needed to defend legal claims |
| Subscription data we hold (customer and subscription: identifiers at the Payment Partner, plan, status, end of period) | deleted at once with the workspace |
| Technical records of notices from Stripe (identifier, type and status of the event and the related object; no name, e-mail or payment details) | 90 days from the processing of the notice; not part of the workspace and not deleted when the account is deleted, deleted when this period ends. They contain identifiers of Stripe objects, so we treat them as pseudonymised personal data |
| Receipts, payment details, payment and refund history | kept by the Payment Partner as an independent controller under its policies and the law; we do not keep them |
| Our accounting and tax records (for example statements of payouts from the Payment Partner and records of refunds, where they contain personal data) | documents subject to the Czech VAT Act **10 years** from the end of the tax period in which the supply took place (Section 35 of the VAT Act); other tax records for the period for assessing the tax (usually 3 to 10 years). Receipts for payments are issued by the Payment Partner; we keep only our own records. Legal basis: legal obligation (Art. 6(1)(c) GDPR) `[[LAWYER: verify which documents under Section 35 of the VAT Act we actually keep ourselves, and whether we keep a tax record or full accounts (the periods differ)]]` |
| Analytics data (with consent) | events at most 1 year; retention of the person profile in PostHog `[[VERIFY: we do not delete the PostHog profile ourselves; task T3.5 verifies this before analytics is switched on, it is off today]]` (see below) |

**Deleting your account:** go to Settings → Data & privacy. For security, we
first ask you to sign in again and to confirm the deletion after a warning.
Deletion takes place immediately and cannot be undone. Before deleting, you can
download your data free of charge in Settings → Data & privacy (JSON, or a ZIP
of CSV files). The data of your
workspace is removed from the database at once (portfolios, transactions,
notes, broker connections, the record of acceptance of the terms in the
workspace, our subscription records, sessions and security records), and so is
your sign-in identity in Firebase. Only the narrow evidence record (see below)
is not deleted at once. It disappears from backups no later than the period
stated above. If you have an active subscription, deletion ends it at once;
within the withdrawal period (14 days, conditions in Section 6.1 of the
terms) we refund the price paid in full (the terms, Sections 6.3 and 8.3a), later the remaining part of
the period is not refunded (the terms, Sections 6 and 8.3). This does not
affect your statutory rights in case of defective performance of a digital
service.

**What remains after deletion (exceptions to immediate erasure):**

- **Evidence records** (acceptance of the terms, confirmation of age 18+,
  versions of the terms and of this policy, withdrawal and refund) – 3 years
  from the end of the contract or the deletion of the account (for the record
  of withdrawal and refund, from its creation) for accounts that paid or
  withdrew with a refund, 1 year from the deletion of the account for the
  others. Without the e-mail, under a pseudonymous
  identifier. They serve to defend legal claims (Art. 17(3)(e) GDPR). A record
  contains only a pseudonymous identifier (a keyed hash), versions of the
  documents, amounts and times, no e-mail and no name. On an access request
  (Art. 15 GDPR) we will release it if you enable us to identify it (for
  example by the e-mail address from which the hash is computed)
  `[[LAWYER: verify that this identification method is sufficient]]`.
- **Trial abuse-prevention records** – keyed hashes of the e-mail address and
  of the broker data for 90 days and the hash of the IP address for 30 days,
  always from the creation of the hash (deleting the account does not extend
  the period). They are not your raw data but (because we hold the key) pseudonymised
  personal data; we keep them on the basis of legitimate interest so that the
  same person cannot repeat the trial. We handle an objection or an erasure
  request about this record as described in Section 7.
- **Technical records of notices from Stripe** (see the table above).
- **Receipts and payment details at the Payment Partner** (Stripe/Link), which
  is an independent controller; we delete your customer record there together
  with your account, and Stripe keeps, under its own policies, only the records
  of payments that it is required by law to keep.
- **Erasure record** (random identifiers, the time of erasure and, where
  applicable, your Stripe customer identifier), so that we can repeat the
  erasure after a restore from a backup and prove it – 30 days, longer only
  until the record at Stripe is deleted.
- **E-mails at Brevo** – delivery records for as long as Brevo keeps them.
- **The analytics profile in PostHog**, if you gave consent to analytics:
  retention `[[VERIFY: see the table above]]`.
- **Support communication** – 1 year after resolution; for complaints,
  withdrawals, grievances and GDPR requests 3 years after resolution.
- **Accounting and tax records** – as stated in the table above (documents
  under the VAT Act 10 years).
- **Operational logs** – 30 days.
- **Error reports in Sentry** – at most 90 days; they contain no name, e-mail,
  IP address or portfolio content.

Cancelling a subscription **does not delete** your account – it only moves
the account to the Free plan.

## 7. Your rights

You have the right to:

- **access** the data we hold about you;
- **rectify** inaccurate data;
- **erasure** ("right to be forgotten") – you can delete your account
  yourself in the app; records that survive account deletion (see Section 6)
  we will erase on request unless there is a reason to keep them. Evidence
  records (acceptance of the terms, withdrawal, refund) and records we must
  keep by law we cannot erase until their period ends (Art. 17(3)(b) and (e)
  GDPR);
- **restrict** processing;
- **data portability and retrieval of content** – you can download the data
  and content you entered into or created in the Service (including notes) at
  any time, free of charge, in a commonly used machine-readable format (JSON,
  CSV), also after cancelling a paid subscription and after withdrawing from
  the contract;
- **withdraw consent** (e.g. to analytics) at any time in cookie settings,
  without affecting earlier processing;
- **lodge a complaint** with the Czech Office for Personal Data Protection
  (Úřad pro ochranu osobních údajů), Pplk. Sochora 27, 170 00 Prague 7,
  `https://uoou.gov.cz`, or with the supervisory authority in another EU
  Member State – under Art. 77 GDPR, in the country of your habitual
  residence, place of work or the place of the alleged infringement.

**Right to object.** You may object at any time, at support@portfyl.com, to
processing we carry out on the basis of legitimate interest (security,
protection of legal claims, the trial abuse-prevention records above and the
abuse checks of the referral program). We will stop that processing unless we show
compelling legitimate grounds that override your interests.

**Trial abuse-prevention records.** A hash is one-way (keyed), so it does not
show whom it belongs to by itself; because we hold the key and the e-mail
address, we can recompute it, and it therefore remains pseudonymised personal
data. If you want your hash removed (objection
or erasure), write from the e-mail address concerned. For a broker hash you
**must give the broker account number** (the broker's name alone is not
enough): after the account is deleted, the record holds only a hash of the
account number with no link to the e-mail, so without the number we cannot
find it. Such a hash is then deleted automatically at the latest 90 days after
it was created. We will recompute the hash from that value and remove the
matching record. We reply only to the e-mail address the request came from and
do not tell a third party whether a hash existed. After removal, a repeated
trial may no longer be recognised; there is no other consequence for you.

We keep a short record of how each erasure request or objection against a hash
was handled (date, type of request, result, date of erasure). It does not
contain your deleted e-mail address or the hash.

Send requests to **support@portfyl.com**. We will reply within one month; in
justified cases we may extend this by a further two months and will tell you
in advance. To
protect your account, we may ask you to confirm that the request comes from
your account's e-mail address.

## 8. Cookies and browser storage

**Necessary or requested by you (no consent needed, Section 89(3) of Act
No. 127/2005 Coll.)** – the Service does not work without them, or would not
remember your settings:

| Name | Type | Purpose | Duration |
|---|---|---|---|
| `__Host-portfyl_session` | cookie | keeps you signed in (random session identifier) | up to 30 days (ends sooner after 14 days without use) |
| `portfyl_analytics_consent` | first-party cookie shared by `portfyl.com` and subdomains | remembers your analytics consent choice; it stores the decision (accepted or rejected), the version of the banner text and the time of the decision (in the form `decision.version.time`, the time as Unix seconds), so that we can prove consent; an older value without version and time (just "accepted" or "rejected") is still read as a valid decision | 180 days |
| `sb_theme`, `sb_theme_style`, `sb_palette`, `sb_currency`, `sb_portfolio_id`, `sb_view_mode`, `portfyl_language`, `portfyl_landing_language` | localStorage | appearance, currency, selected portfolio, view mode, and app and landing-page language | until you clear them |
| `portfyl_intended_broker` | localStorage | remembers the broker you checked before signing up `[[LAWYER: DirectCase notes weaker support for this item in the "necessary" exemption of Section 89(3); see answer 7.3]]` | until you clear it or create your first portfolio |
| `portfyl_onboarding_connect` | localStorage | remembers that you chose to connect a broker during first-run setup (only the broker key and a time), so the step reopens after a closed tab or a return from checkout | 24 hours, then deleted on the next read |
| `portfyl_preferences_confirmed` | localStorage | remembers that you confirmed your language and currency | until you clear it |
| `portfyl_trial_notice:<workspaceId>` | localStorage | remembers that you closed the trial notice | until you clear it |
| `sb_dashboard_layout_v3`, `sb_dashboard_widget_order_v4`, `sb_dashboard_widgets_hidden`, `sb_dashboard_phone_open_v1`, `sb_stock_report_sections`, `sb_stock_report_tabs`, `sb_bottom_nav_items` | localStorage | dashboard layout, stock-detail settings and the phone bottom bar | until you clear them |
| `sb_dismissed_alerts:<portfolioId>` | localStorage | which signals on the dashboard you closed | until you clear them |
| `portfyl.pastDueHidden.<workspaceId>`, `portfyl_stale_build_reload_at`, `portfyl_landing_suggestion_dismissed` | sessionStorage | hiding the failed-payment notice, a one-off reload after a new version is deployed, and hiding the language offer on the landing page | until you close the browser tab |
| `__cf_bm` and other Cloudflare cookies | cookie | bot and attack protection | up to 30 minutes |

**Analytics (consent only)** – PostHog Cloud EU. These are stored only after
you accept analytics:

| Name | Type | Purpose | Duration |
|---|---|---|---|
| `ph_<project>_posthog` | cookie and localStorage | visitor and session identifier for analytics | as set by PostHog, typically 1 year |
| `portfyl_captured_once:*`, `portfyl_activation_v1:*` | localStorage | so one-time events are not sent twice and activation state is remembered | until you clear them |

We measure only a fixed list of events (e.g. "opened the demo", "created a
portfolio"). After sign-in we link them to an internal account identifier (a
pseudonym), not to your e-mail or name. We never collect your e-mail, name,
portfolio contents, transactions, amounts or notes. Session recording is
disabled. **If you reject analytics or have not yet decided, we send nothing
to PostHog**, and no analytics cookies or storage are created.

**Sign-in with Google.** Google's sign-in script (Google Identity Services) is
loaded **only when you click the "Continue with Google" button**, and also
when a user signed in with Google clicks "Confirm with Google" in the dialog
for deleting a workspace (to re-confirm identity before deletion). Hovering
over or focusing the button does not load it. Only
after the click does Google receive your IP address and browser data and
may store its own data in your browser under its own policies (see Section 4).
For users who sign in with a password, the Google script is not loaded in that
dialog.
This is a service you explicitly request, so no consent is needed (Section
89(3) of Czech Act No. 127/2005). Portfyl does not see this data.

When a new account is created, the Cloudflare Turnstile bot check runs in
your browser (Cloudflare's script and frame, `challenges.cloudflare.com`) and
we verify its one-time result with Cloudflare, passing it your IP address and
browser data. Nothing is stored by Portfyl for it. For DNS, the network and
protection, Cloudflare is our processor (Section 4); for Turnstile it may also
use the data for its own purposes (improving its service, recognising bots), and
would then be an independent controller for that part `[[VERIFY: the current
Turnstile terms and Cloudflare's data processing agreement, what Turnstile
stores and reads in the browser and for what purpose; the role and the need for
consent follow from that; DirectCase answers 7.1 and 8.5, CHECK.md 5.9]]`.
`[[LAWYER: does Turnstile's device check fall under the ePrivacy "strictly
necessary" exemption?]]`

We do not use advertising or third-party tracking cookies.

## 9. Security

We protect data with, among other things, encrypted connections (HTTPS),
encryption of API keys and webhooks with keys managed in Google Cloud KMS,
database-level separation of each user's data, revocable sessions and
security event logging. Portfolio contents and secrets are excluded from
operational logs.

## 10. Changes to this policy

We may update this policy. We will tell you about material changes in advance
by e-mail or in the app. The current version is always at
https://portfyl.com/privacy.

## Related

- Architecture: [[Account deletion and data lifecycle]] · [[Secrets and security]] · [[Portfyl]]
- Code: [[data_retention]] · [[workspace_export]] · [[account_deletion]]
- Docs: [[legal/zasady-ochrany-osobnich-udaju-cs]] · [[compliance/data-processing-inventory]]
