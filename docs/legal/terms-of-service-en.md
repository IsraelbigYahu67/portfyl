# Portfyl Terms of Service

> **DRAFT – DO NOT PUBLISH.** Items marked `[[TODO]]` must be filled in and
> the text reviewed by a Czech lawyer. Open points are listed in
> [poznamky-pro-pravnika.md](poznamky-pro-pravnika.md). This English version
> mirrors [podminky-uzivani-cs.md](podminky-uzivani-cs.md).

Effective from: `[[TODO: publication date]]` \
Text last updated: 7 December 2026 \
Version: 0.3 (draft)

## 1. Who operates the service

The Portfyl service available at `portfyl.com` and `app.portfyl.com` (the
"**Service**") is operated by:

**Jakub Zoubek**, a sole trader under the Czech Trade Licensing Act \
Registered business address: Brusinková 1983, 252 28 Černošice, Czech Republic \
Company ID (IČO): 67772366 \
The Operator is a VAT payer (value added tax, DPH). \
Telephone: `[[TODO: telephone number; a voicemail is enough, owner's decision]]` \
E-mail: **support@portfyl.com**

(the "**Operator**", "**we**", "**us**").

These terms govern the relationship between the Operator and everyone who
creates an account in the Service (the "**User**", "**you**"). By
registering, you confirm that you have read and accept them.

You conclude the contract for the Service, including the paid plans, with the
Operator; the Operator is your seller. Payments for paid plans are collected,
tax is handled and receipts for them are issued by the Payment Partner
(Section 5.1), which acts only as payment partner and *merchant of record*,
**not as the seller**. The Operator is responsible for the Service, for
defects, and for withdrawal under Section 6; you can exercise your right of
withdrawal towards the Operator and also through the Payment Partner's
support.

## 2. What the Service is – and what it is not

2.1 Portfyl is a software tool for **tracking and analysing your own
investment portfolio**. It lets you import transactions from brokers (by file
or API connection) and calculate performance, allocation, dividends and
other metrics.

2.2 **Portfyl is not an investment adviser or a securities dealer.** The
Service does not provide investment advice, investment recommendations or any
other investment service within the meaning of Czech Act No. 256/2004 Coll.,
on Capital Market Undertakings, does not execute, receive or transmit orders,
does not hold your money or financial instruments, and does not provide tax
or accounting advice.

2.3 All data, charts and calculations (such as valuations, fair value,
dividend forecasts) are **for information only**. They are based on data from
brokers and third parties and on estimates, so (especially third-party data)
they may be delayed or incomplete; we tell you this in advance and it is the
nature of such data. Analyst ratings (e.g. "Buy", "Sell") and price targets are shown as
published by third parties, with their source and date; Portfyl does not
create, modify or assess them, and they are not Portfyl's recommendation. You
make every investment decision yourself and at your own risk. Past performance does not guarantee future returns. This does not
affect your rights for defects under Section 7 where the Service itself does
not work as we described it or as you can reasonably expect.

2.4 **Functionality and compatibility.** The Service is a web application. You
use it in a current version of a common web browser with JavaScript enabled,
with the cookies needed to sign in (see the Privacy Policy, Section 8) and an
internet connection; you install nothing. Importing from a broker depends on
the export format or interface of that broker (Section 9). We list the
supported brokers and file formats in the Service.

## 3. Account, registration and workspace

3.1 The Service is only for people **aged 18 or over** with full legal
capacity. By registering you confirm this. If we learn that an account belongs to someone under 18, we
will close it and delete its data, and we will refund the price paid for the
unused part of the period.

3.2 You can register with an e-mail and password or sign in with Google.
Technical details of identity verification and of the data processed at
sign-in are in the [Privacy Policy](privacy-policy-en.md).

3.3 Your account is personal. Do not share your login details; you are
responsible for keeping them secure. Please report any suspected misuse
immediately to support@portfyl.com.

3.4 Provide accurate details when registering, especially a working e-mail
address – we use it for important account notices and changes to these
terms.

3.5 To protect the Service from automated sign-ups, creating a new account
may require an automated bot check (Cloudflare Turnstile). It is shown only
when a new account is created. `[[LAWYER: confirm that this check needs no
separate consent; see notes, point 10.]]`

3.6 **Workspace.** Your data is stored in your workspace, which only you
manage as its **Owner**. The Service does not currently offer sharing a
workspace with other users. If we introduce it, we will add sharing rules
following the procedure in Section 16.

3.7 If you upload data of other people to the Service (for example
transactions of a joint account, or of a broker account held by another
person), you are responsible for having the right to do so and for not
infringing the rights or obligations owed to those people or to the broker.
Personal data is processed in accordance with the
[Privacy Policy](privacy-policy-en.md).

## 4. Plans and free trial

4.1 The Service is offered as a **Free** plan and the paid **Investor** and
**Pro** plans. The current features, limits and prices are always shown on
the Pricing page (`[[TODO: pricing URL once published]]`). Prices are final and include VAT
where applicable.

4.2 Paid plans are paid **monthly**.

4.3 A new account gets a **free** trial of the **Pro** plan; there is one
trial per person (Section 4.5). The length of the trial is shown at
registration (currently 10 days). No payment card is needed and nothing is
charged automatically. When the trial ends, the
account **switches to the Free plan** unless you explicitly order a
subscription. A trial never turns into a paid subscription by itself, and your
data is not deleted when it ends.
`[[DECIDE: if the trial requires a payment card and converts automatically,
this clause must be rewritten and the User reminded before the first
charge.]]`

4.4 When you move to a lower plan or to Free, your data is kept; features
beyond the new plan simply become unavailable.

4.5 **One trial per person.** We withhold the trial, or end it early, only in
these cases:

- (a) **at registration:** the same e-mail mailbox already had a trial (e-mail
  addresses are compared without upper/lower case, without a `+tag` part and,
  for Gmail, without dots); the e-mail domain is on a list of disposable
  e-mail domains; or three accounts with a trial have already been registered
  from the same network (IP) address in the last 30 days;
- (b) **after a broker import or sync:** the same broker account or the same
  transaction history was already used for a trial by another Portfyl account;
  the trial then ends early.

Deleting an account and registering again does not renew the trial. The
account itself is not affected: it stays on the Free plan, your data is kept
and you can order a paid plan at any time. The Service shows that the trial
was withheld or ended early; in case (b) it also shows the reason, in case (a)
we do not say which reason applied. We compare keyed (pseudonymised)
fingerprints, not the raw data; details, retention and how to object or ask
for erasure are in the [Privacy Policy](privacy-policy-en.md), Sections 2, 6
and 7. If you think this is a mistake (for example a shared network), write to
support@portfyl.com. `[[LAWYER: is withholding or ending a trial on these
signals compatible with consumer law and with the landing claim "every new
account gets 10 days"?]]`

4.6 After the trial, or on the Free plan, your data is kept. Items beyond the
Free limits become read-only (as in 4.4) until you subscribe or remove them.

## 4a. Referral program

`[[LAWYER: the whole of Section 4a is a new draft (2026-11-29) that nobody has reviewed; open questions are in the notes, point 11. The program is off in the Service until the Operator switches it on.]]`

4a.1 **What the program is.** A user with an account can get a personal
referral link with a code in the Service. When a new user registers through
that link, we record who referred them (the "**referrer**" and the
"**invitee**"). The program is voluntary and you can use the Service without
it. The program runs only if the Operator switches it on in the Service; until
then no referral code is stored or recorded.

4a.2 **The invitee.** The referral code is used only to assign the referrer.
The invitee gets the trial under Sections 4.3 and 4.5 exactly like any other
new user; the code gives them no further benefit.

4a.3 **When the entitlement arises.** The referrer's entitlement to the reward
arises only when the invitee's workspace **pays its first invoice** for a paid
plan (Section 5). Registration, the trial or an order that has not been paid do
not create an entitlement.
`[[DECIDE: what happens to the reward if the invitee's first payment is
refunded (for example on withdrawal under Section 6); not decided yet.]]`

4a.4 **The reward.** The reward is **1 month of the Pro plan**, granted as a
right of access to the Service. It is not a payment, a discount or a credit; it
has no monetary value and cannot be paid out, transferred to another user or
exchanged. If you have a paid subscription when the entitlement arises, the
reward is for now only recorded; it is not applied to the price or to the
subscription payment, and the Operator does not promise any other way of
applying it.

4a.5 **Limit.** At most **12 referrals per year** are rewarded for one
referrer. `[[TODO: calendar year or the last 12 months; to be filled in from
the W3-a1 report.]]`

4a.6 **No abuse.** You must not refer yourself, create duplicate or sham
accounts, or use the program in a way that breaches Section 10 (including
unsolicited messages). When sharing the link you must not make false or
misleading statements about the Service. A referral that we find, or have
reasonable grounds to believe, to be abuse, or that matches the referrer on the
signals we use for the trial (Section 4.5), is rejected and no reward arises.
The rejection is **silent**: we do not tell anyone that a referral was rejected
or why. The invitee's account is not affected and stays fully usable.
`[[LAWYER: is a silent rejection of a referral, without telling the referrer,
compatible with consumer law and the principle of transparency; notes, point
11.]]`

4a.7 **Privacy.** We do not show the referrer who registered or paid through
their link; they see only summary counts. We do not tell the invitee who
referred them. How personal data is processed in the program is described in
the [Privacy Policy](privacy-policy-en.md).

4a.8 **Changing or ending the program.** We may change, suspend or end the
program at any time. `[[LAWYER: how a change to the program is announced,
whether Section 16 applies to it and what happens to entitlements that have
already arisen; not decided yet.]]`

## 5. Payments and subscriptions

5.1 **Who is the seller and who takes the payment.** The seller and your
contracting party is the Operator (Section 1). Payments for paid plans are
processed and collected, as payment partner and *merchant of record*, by
**Sold through Link, LLC**, an affiliate of Stripe that provides the service
under the **Link** brand (Stripe Managed Payments) `[[TODO: address / seat of
Sold through Link, LLC and contact as shown in the buyer terms at checkout]]`
(the "**Payment Partner**"). The Payment Partner collects the payment, handles
tax and issues receipts for the payment. It is **not the seller** and does not
become a party to the contract for the Service. It handles payment questions
and payment disputes under its buyer terms, which you will see at checkout; it
may also carry out refunds (Section 6.4). **The Operator is responsible for the
Service, its content, defects and withdrawal.** The charge appears on your
statement as `LINK.COM* PORTFYL`. The Operator never sees your card details.

5.2 **Automatic renewal.** A paid subscription is concluded for an indefinite
period with a **monthly** billing period and **renews automatically** for
another month at the same price (Section 5.4) until you cancel it. The price
for the next month is charged at its start. You can cancel at any time
(Section 5.3); cancellation takes effect at the end of the month already paid
for, and nothing is charged after that.

5.3 You can cancel at any time in your account settings or on the Link
website (link.com), where you manage your orders; the link is also in your
payment receipt. Cancellation takes effect at the end of the period already
paid for; until then you keep paid features. The account then moves to the
Free plan. Cancelling a subscription does not refund the price already paid
for the running period (unless Section 6 on withdrawal or Section 7 on defects
applies). You can also end a subscription at once by deleting the workspace
(Section 8.3).

5.4 We may change the price of a paid plan only for these reasons: (a) a
change in tax law or the VAT rate, or in other charges set by law; (b) a
material change in the costs of suppliers the Service depends on (in
particular hosting, payment services and market-data licences); (c) a change in
the scope or content of the plan that the price reflects. We will notify you
of a price change by e-mail at least **30 days** in advance and state the
reason. The new price applies only from your next subscription period. If you
disagree, you may cancel without any penalty within 30 days of the notice or
of the change taking effect, whichever is later; we will refund any higher
price already paid for the time after cancellation.

5.5 **Failed payment.** If the payment for the next subscription period
cannot be collected, you keep the paid features for **14 days** (grace
period), during which you can correct your payment details and the payment
can be retried. If the payment is not made by the end of this period, the
account **moves to the Free plan**. Your data is kept (as in 4.4 and 4.6) and
you can subscribe again at any time.

5.6 **Contract confirmation.** After your first payment we will send you by
e-mail, without undue delay, a confirmation of the contract with the plan, the
price, information on automatic renewal, these terms as in force at the time of
the order (as a PDF), information on the right of withdrawal and the model
withdrawal form. The Payment Partner sends you the payment receipt separately.
`[[VERIFY: the confirmation e-mail has to be built (backend/emails/), or check
that the Stripe receipt contains this information and rewrite this Section
accordingly]]`

## 6. Right of withdrawal (consumers)

6.1 **Right of withdrawal.** If you are a consumer, you have the right to
withdraw from the contract for a paid subscription within 14 days without
giving any reason. The period runs from the day the contract is concluded,
that is the day of your first paid order (confirmed by payment); registration
or the free trial does not start it. The period **ends at the end of the 14th
day after the day the contract was concluded, at 24:00 Europe/Prague time**. If
that day is a Saturday, Sunday or public holiday, the period ends at the end of
the next working day.

**Consent to an immediate start does not remove the right.** When you order,
we ask for your express consent for the Service to start at once (we provide
the paid service before the period ends only at your express request,
Section 1824a(3) of the Czech Civil Code). This consent does **not** remove the
right to withdraw from a monthly subscription: the right would be lost only
once the service has been fully performed (Section 1837(a) of the Civil Code),
which does not happen within 14 days for a subscription of indefinite duration.

6.2 **How to withdraw.** You may withdraw in any of these ways:

- **with the button in the Service:** in `[[VERIFY: location of the button,
  e.g. Settings → Subscription]]` a button **"Withdraw from contract"**
  ("Odstoupit od smlouvy") is available throughout the period. After using it
  you fill in or confirm your name, the contract details and an e-mail address
  for the confirmation, and send the withdrawal with the button **"Confirm
  withdrawal from contract"** ("Potvrdit odstoupení od smlouvy"). Without
  undue delay we send a confirmation of receipt to that e-mail address,
  including the content of the withdrawal and the date and time it was sent
  (Section 1830a of the Civil Code, Act No. 159/2026 Coll., effective from
  1 January 2027). `[[VERIFY: the button and the confirmation e-mail are being
  built; before publication check that this text and the location match what is
  deployed. Give the same information about the button and its location on the
  pricing page before the order (Section 1820(1)(i) of the Civil Code as amended
  by Act No. 159/2026 Coll.)]]`
- **by any clear statement addressed to the Operator** (Jakub Zoubek,
  Brusinková 1983, 252 28 Černošice, Czech Republic, support@portfyl.com), for
  example by letter or e-mail; you may use the model withdrawal form attached
  to these terms, but it is not obligatory;
- **through the Payment Partner's customer support** (link.com); the period is
  preserved even if you submit the withdrawal there (Section 6.4);
- **by deleting your workspace** in your account settings (Section 8.3) within
  the period in Section 6.1; such deletion counts as withdrawal from the
  contract.

To meet the deadline, it is sufficient that you send your withdrawal before the
period expires. We will confirm receipt of your withdrawal by e-mail.

6.3 **Effects of withdrawal: full refund.** If you withdraw from this contract,
we will reimburse to you without undue delay, and at the latest within 14 days
of the day we receive your withdrawal, **the full price paid**, even if you
have used the paid features since ordering and even if you expressly asked for
them to start immediately. In that case the law would allow us to charge an
amount proportionate to what has already been provided (Section 1834 of the
Czech Civil Code); the Operator does not charge it. This is the **Operator's
policy, which goes beyond the legal minimum**. We will use the same means of
payment you used for the payment, unless you expressly agree otherwise; you
will not incur any fees as a result. On withdrawal the subscription ends and
the account moves to the Free plan (your data is kept, as in Section 4.4),
unless you deleted the workspace.

6.4 **Whom to address the withdrawal to and who pays the refund.** The seller
is the Operator, which is therefore responsible for handling the withdrawal;
you can send it to the Operator, or also submit it through the Payment
Partner's support (link.com). The Operator accepts the withdrawal even when
the Payment Partner records it first, and the period is preserved by sending
it to either of them. The payment was accepted through the Payment Partner, so
the Operator makes the refund through the Payment Partner, or the Payment
Partner makes it directly. This does not affect your right of withdrawal under
this Section or your rights for defects under Section 7. The Payment Partner's
terms on refunds may be more favourable to you than this Section.

6.5 **After the 14 days.** After the period in Section 6.1 has expired, when you
end the contract yourself the remaining part of the paid period is not
refunded, with the exceptions in Section 8.3a(b) and (c). You can cancel the
subscription so that it runs to the end of the paid period (Section 5.3). This
does not affect your rights for defects (Section 7) or other statutory consumer
rights.

6.6 **Renewal and a new order.** An automatic monthly renewal of the same
subscription does not start a new withdrawal period. If you order a paid plan
again after the previous subscription has ended, that is a new contract and the
period in Section 6.1 runs again. A scheduled plan change at the end of a
period (for example from Investor to Pro)
`[[LAWYER: does a plan change, especially a price increase, create a new
contract and a new period? Until decided it is assumed not.]]`

`[[LAWYER: open questions (not to be resolved without a lawyer): (a) confirm
that under the Stripe Managed Payments terms (Link is merchant of record, not
the seller) the Operator is the seller towards the consumer and that the
consumer gets the identity of both; who sends the confirmation of the contract
on a durable medium (Article 8(7) of Directive 2011/83/EU) and how Link
support passes withdrawals on to the Operator; (b) whether the paid
subscription is a "service" (Article 16(a) of the Directive, proportionate
payment) or "digital content" (Article 16(m)); the press release in case
C-234/25 Sky Österreich (9 July 2026) speaks of a service, the full judgment
has not been read; (c) whether an in-app tick box before the redirect to
Stripe is enough for the express request for immediate start (Article 8(8) of
the Directive); (d) whether deleting the workspace is a withdrawal and whether
a record of the withdrawal and payment must be kept; (e) shifting the end of
the period over a weekend or holiday (Section 607 of the Civil Code,
Regulation 1182/71) and the time zone for consumers outside the Czech
Republic.]]`
`[[VERIFY: wording of the notice and form against the current Government
Regulation No. 29/2023 Coll. as amended by No. 66/2026 Coll., and Section 1832
of the Civil Code (refund period).]]`

## 7. Defects and complaints

7.1 The Service is a digital service. You have statutory rights for defects
under Section 2389a et seq. of the Czech Civil Code for as long as we provide
the Service to you. During that time we also provide the updates, including
security updates, needed to keep the Service in conformity. If there is a
dispute about whether the Service was in conformity, the burden of proof is on
us.

7.2 Send complaints to support@portfyl.com, describing what does not work,
when it happened and which browser or device you used. We will confirm
receipt by e-mail and resolve the complaint without undue delay, within
**30 days** at the latest.

7.3 If we do not remedy a defect within a reasonable time, you are entitled
to a reasonable price reduction or – unless the defect is minor – to
terminate the contract. On termination we will refund the proportionate price
for the period the Service was defective **and the price paid for the period
after termination**.

7.4 **Out-of-court dispute resolution:** consumers may contact the Czech
Trade Inspection Authority (Česká obchodní inspekce), Štěpánská 567/15,
120 00 Prague 2, `https://adr.coi.cz`. A consumer may also go to court; if
you are a consumer resident in another EU Member State, you may under
Regulation (EU) No 1215/2012 also sue in the courts of the place where you
live.

Compliance with the Operator's consumer obligations is supervised by the Czech
Trade Inspection Authority (www.coi.cz) and, for personal data protection, by
the Office for Personal Data Protection (www.uoou.gov.cz). The Operator has not
adopted any code of conduct.

## 8. Your data

8.1 Data you upload to the Service (transactions, notes, portfolios, etc.)
**belongs to you**. You only grant us the permission we need to run the
Service (storage, calculation, display, backup).

8.2 You can **export** your data at any time in your account settings, in a
machine-readable format (JSON). The export contains the data of your
workspace, in particular portfolios, transactions, notes, watchlists, alerts,
allocation targets, custom benchmarks, options and Polymarket positions,
cash-interest settings and notifications, and basic data about connected
brokers (including balances and positions from the last sync). The export
**does not contain** access keys, tokens and other secrets, security and
operational records (for example sign-in sessions, usage counters, deletion
state), market-data caches or internal identifiers. Values the Service
continuously calculates from your data (for example performance) are not
included; they can be recalculated from the exported data. Details are in the
[Privacy Policy](privacy-policy-en.md).

8.3 You can **delete** your account and workspace at any time in your account
settings. **Deletion is immediate and irreversible:** once confirmed (by
typing the workspace name and re-authenticating), your data is removed and
cannot be restored. **Please export your data first (Section 8.2).** Deleting a
workspace with an active subscription ends the subscription immediately;
whether the price paid is refunded is governed by Section 8.3a. We will point
out the consequences of deleting a workspace with a subscription in the
deletion dialog and ask for your express consent before deleting. Payment receipts and records are kept by the Payment Partner as an
independent controller (Section 5.1). Copies of deleted data may remain for
at most **7 days** in database backups kept for disaster recovery and are then
overwritten; we do not restore data from backups on request. Which data is
kept even after deletion (for example technical marks that prevent repeated
use of the trial) and for how long is described in the
[Privacy Policy](privacy-policy-en.md).

8.3a **Deleting your account or cancelling during a paid period.**

(a) **Within 14 days of your order** (the period under Section 6.1), deleting
your workspace counts as withdrawal from the contract and we refund **the full
price you paid**, even if you used the paid features. The law would allow us to
keep a proportionate amount (Section 1834 of the Czech Civil Code); we do not
claim it (Section 6.3).

(b) **After that period**, deleting your workspace or cancelling your
subscription **does not refund the remaining part of the paid period**. If you
want to use paid features until the end of the period you paid for, cancel the
subscription first (Section 5.3); your account stays active and you can delete
it afterwards. Before you delete an account with an active subscription, the
app warns you about this explicitly.

(c) Point (b) does not apply, and we refund the proportionate price for the
time after termination, if you end the contract because of a defect in the
Service that we did not remedy (Section 7.3), because of a change to the
Service, the price or these terms (Sections 5.4, 13.2 and 16), or if we close
your account without you having materially breached these terms (Sections 15.2
and 15.3).

(d) Deleting your account is never conditional on payment or on the end of the
paid period; you can exercise your right to erasure of personal data at any
time.

`[[DECIDE: within 14 days the full price is refunded (variant B, today's
behaviour). Variant A (proportionate amount under Section 1834 of the Civil
Code) requires code and pricing-page changes; wording is in
docs/legal/poznamky-pro-pravnika.md, point 34.]]`

8.4 You are responsible for the accuracy and completeness of the data you
upload. We recommend keeping your original broker statements.

8.5 Personal data is processed in accordance with the
[Privacy Policy](privacy-policy-en.md).

8.6 **Switching provider and retrieving your data.** You may end the contract
at any time and move your data to another provider or to yourself. The export
under Section 8.2 contains all data categories listed there, in
machine-readable JSON format. If the contract ends other than by you deleting
your workspace (for example when the Service ends under Section 15.3 or your
account is closed under Section 15.2), we keep your data available for export
for at least **30 days** after the contract ends and then delete it. We charge
nothing for export or for switching provider. `[[VERIFY: the app must allow
export for a blocked account and retain the data for 30 days; otherwise this
Section cannot be promised]]`

## 9. Broker connections and third-party services

9.1 If you connect a broker account (e.g. Trading 212, Interactive Brokers,
eToro) or another service (e.g. Discord), you do so at your own choice. Your
relationship with that third party is governed by its terms; we are not
responsible for its services. Make sure the broker's terms allow a third-party
service to use your API key.

9.2 A broker is connected with your own API key or token. We recommend using
**read-only** keys. By connecting, you **authorise** us to use the key solely
to read data about your account and to synchronise your portfolio. Portfyl
never places trades. Keys are stored encrypted.

9.3 We obtain market data (prices, exchange rates, fundamentals) from third
parties. Prices in the Service are updated with a delay of up to
`[[TODO: e.g. 15 minutes]]` and are not intended for real-time trading;
fundamentals are updated `[[TODO: e.g. daily]]`. We are liable under Section 7
for errors we cause when obtaining or processing the data.

9.4 **Revoking access.** You can end Portfyl's access to your broker at any
time (a) at the broker – by revoking or deleting the API key or token in its
settings, and/or (b) in the Service – by disconnecting the broker in the
settings, which deletes the stored key. Data already downloaded into Portfyl
stays in your portfolio until you remove it or delete your account
(Section 8.3).

9.5 We are not responsible for outages or changes of a broker's API, or for a
broker revoking, restricting or discontinuing your key; in that case
synchronisation stops until you restore the connection. This does not affect
your rights for defects under Section 7 where the cause is a defect of the
Service itself.

## 10. Acceptable use

10.1 When using the Service you must not:

- circumvent security, plan limits or the separation of other users' data;
- upload or distribute malicious code through the Service, or use it to send
  unsolicited messages (spam);
- scrape, overload or disrupt the Service;
- reverse-engineer the Service except where the law allows it;
- use the Service, its outputs or data from it to build a competing product
  or service;
- resell or mass-distribute the Service or data from it (especially
  third-party market data);
- upload unlawful content or content that infringes third-party rights;
- use the Service in breach of the law.

10.2 **Exception:** you may freely share your own results and screenshots of
your own portfolio (for example on social media or with your adviser). You
may not, however, mass-distribute the third-party market data the Service
displays.

10.3 **Reporting illegal content and moderation.** Content you upload to the
Service is not visible to other users and we do not moderate it automatically.
If you believe the Service contains illegal content, notify us at
support@portfyl.com, stating why you consider it illegal, where it is, your
name and e-mail (not required for reports of offences against children) and a
statement that you are reporting in good faith. We will confirm receipt and
inform you of the outcome without undue delay. If we restrict your content or
account, we will send you a statement of reasons (Section 15.2).

## 11. Intellectual property and licence

11.1 The software, design, the Portfyl name and logo, texts and other content
of the Service (other than data you upload) are protected by Czech Act No.
121/2000 Coll. (the Copyright Act) and other laws and belong to the Operator
or its licensors.

11.2 For the duration of the contract the Operator grants you a
**non-exclusive, non-transferable and non-sublicensable licence** to use the
Service for your own purposes within the scope and under the conditions of
these terms. The licence ends with the contract. Users' statutory rights
(for example under Section 66 of the Copyright Act) are not affected.

11.3 Rights to the data you upload remain yours (Section 8.1). No further
rights in the Service pass to you under these terms.

`[[VERIFY: the exact provision on licence contracts (Section 2358 et seq. of
the Civil Code, or Section 46 et seq. of the Copyright Act) and Section 66 of
the Copyright Act.]]`

## 12. Feedback

You send us ideas, comments and suggestions for improving the Service
voluntarily. We may use them freely and without remuneration, and, where they
are protected by copyright, you grant us a non-exclusive, royalty-free
licence to do so; we are, however, not obliged to use them or to respond.

## 13. Availability and changes

13.1 We aim to keep the Service available at all times but **do not
guarantee** any particular level of availability. The Service may be
temporarily unavailable because of maintenance, updates or supplier outages.
This does not affect your statutory rights for defects (Section 7).

13.2 We continuously develop the Service and may change features for valid
reasons (security, legal requirements, technical development, changes to
third-party data or interfaces, improvement of the Service) and at no extra
cost to you. If a change materially and negatively affects your access to or
use of the Service, we will tell you at least 30 days in advance by e-mail. You
may then terminate the contract without any penalty within 30 days of the
notice or of the change, whichever is later, and we will refund the
proportionate price for the time after termination; where technically
possible, you may instead keep the Service unchanged.

## 14. Liability

14.1 We are not liable for investment or other decisions you make based on
data in the Service, or for losses resulting from them, unless the damage
was caused by a breach of our obligations.

14.2 We are not liable for errors, outages or incompleteness of data supplied
by brokers or market-data providers that we cannot influence; this does not
apply where we took the data over or processed it incorrectly. This provision
points out the nature of such data and does not exclude a consumer's rights for
defects (Section 7).

14.3 If you act as a business, our total liability for damage is limited to
the amount you paid us in the previous 12 months, but at least
`[[LAWYER: amount of the cap – a fixed minimum so that the cap is not zero on
the Free plan]]`. If you are a consumer, we are liable to the extent provided
by law and this limit does not apply to you.

14.4 Nothing in these terms excludes or limits liability for damage caused
intentionally or by gross negligence, liability for harm to a person's natural
rights (Section 2898 of the Civil Code), or a consumer's statutory rights, in
particular rights for defects (Section 7) and the right of withdrawal
(Section 6).

`[[LAWYER: amount of the cap for businesses, and whether any cap should be
introduced for consumers at all (it must be compatible with Section 1814 of
the Civil Code and point 1(b) of the Annex to Directive 93/13/EEC); until
decided, only the statute applies to consumers.]]`

## 15. Termination

15.1 You can close your account at any time in your account settings.
Closing the account means deleting the account and data, which is
**immediate and irreversible** (Section 8.3); we recommend exporting your
data first (Section 8.2). If you have a paid subscription, it ends at once
on deletion; whether the price paid is refunded is governed by Section 8.3a
(within the period in Section 6.1 in full, afterwards not, with the exceptions
in Section 8.3a(c)) and Section 6.

15.2 We may suspend or close your account if you materially breach these
terms (especially Section 10) or where security or the law requires it.
Except in urgent cases we will warn you first. We will refund any unused
part of the paid period, unless we closed the account because of your material
breach of these terms. Even then, we let you export your data under Section
8.6, unless that would breach the law or an order of a public authority. We
will inform you of any suspension or closure by e-mail with a statement of
reasons: the facts we rely on, the provision of these terms or of law that was
breached, and how you can contest the decision (at support@portfyl.com, or
before a court or an out-of-court dispute body).

15.3 We may discontinue the Service as a whole with at least **60 days'**
notice. During that time you can export your data, and we will refund any
unused prepaid period.

## 16. Changes to these terms

We may change these terms only for the following reasons: a change in
legislation or a decision of a public authority; a change in the scope or
functioning of the Service (Section 13.2); a change in the terms of suppliers
the Service depends on (in particular payment, sign-in and market data
services); security of the Service; or clarification of the text that does not
change your rights and obligations. We will notify you by e-mail at least **30 days** before a
change takes effect and give the reason. If you disagree, you may terminate
the contract without penalty before that date, or within 30 days of the notice
or of the change taking effect, whichever is later, and we will refund any
unused prepaid period.

## 17. Contact and disputes

17.1 All communication, including the single point of contact under
Regulation (EU) 2022/2065 (Digital Services Act), is handled at
**support@portfyl.com** in Czech or English.

17.2 The contract is governed by Czech law. If you are a consumer resident in
another EU country, you keep the protection of the mandatory laws of your
country.

17.3 The contract is concluded in Czech or English at your choice. For
consumers in the Czech Republic the **Czech version** is binding; in all other
cases the version you accepted at registration prevails. The app is translated
into further languages, but these terms exist only in Czech and English: links
to the terms on the other language versions of the website (for example the
German one) lead to this English text, and the translation of the interface is
not a binding version of the terms. `[[LAWYER: confirm]]`

17.4 If any provision of these terms is or becomes invalid or unenforceable,
the validity of the other provisions is not affected (Section 576 of the Civil
Code).

---

## Annex: Model withdrawal form

*(complete and return this form only if you wish to withdraw from the
contract; using the form is not obligatory. The wording follows the model
withdrawal form in the annex to Czech Government Regulation No. 29/2023 Coll.
as amended by No. 66/2026 Coll., which implements Annex I(B) of Directive
2011/83/EU; there is no official English text of the Czech regulation.)*

**Withdrawal from the contract**

- To: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czech Republic, e-mail
  support@portfyl.com
- I hereby give notice that I withdraw from my contract for the provision of
  the following service: paid subscription to the Portfyl service (plan:
  ……………)
- Ordered on: ……………
- Name of consumer: ……………
- Address of consumer: ……………
- Portfyl account e-mail (to help us find the order): ……………
- Date: ……………
- Signature of consumer (only if this form is notified on paper): ……………

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]]
