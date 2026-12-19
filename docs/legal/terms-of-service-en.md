# Portfyl Terms of Service

> **DRAFT – DO NOT PUBLISH.** Items marked `[[TODO]]` must be filled in and
> the text reviewed by a Czech lawyer. Open points are listed in
> [poznamky-pro-pravnika.md](poznamky-pro-pravnika.md). This English version
> mirrors [podminky-uzivani-cs.md](podminky-uzivani-cs.md).

Effective from: `[[TODO: publication date]]` \
Text last updated: 8 December 2026 \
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
they may be delayed or incomplete; Section 9.3 and the Pricing page describe
the extent of the delay and refresh, and this is an agreed characteristic of
the Service. Analyst ratings (e.g. "Buy", "Sell") and price targets are shown as
published by third parties, with their source and date; Portfyl does not
create, modify or assess them; **they are neither investment advice nor a
recommendation by Portfyl**. You
make every investment decision yourself and at your own risk. Past performance does not guarantee future returns. This does not
affect your rights for defects under Section 7 where the Service itself does
not work as we described it or as you can reasonably expect. It is also a
defect if the data in the Service falls short of the delay, accuracy or
completeness described in Section 9.3 or of what can reasonably be expected of
a service of this kind, whoever caused the error.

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
the Pricing page (`[[TODO: pricing URL once published]]`). The price of a paid
plan is stated in EUR for one monthly billing period and is final, including
VAT. We charge no further fees.

4.2 Paid plans are paid **monthly**.

4.3 A new user who has not yet used a trial gets, at registration, **10 days
of the Pro plan free to try (once per person, no payment card)** under the
conditions of Section 4.5. The length of the trial is shown at registration.
No payment card is needed, nothing is charged automatically and you pay nothing
after the trial. When the trial ends, the account **switches to the Free plan**
unless you explicitly order a subscription. A trial never turns into a paid
subscription by itself, and your data is not deleted when it ends. Whether you
are entitled to the trial is decided by an **automatic comparison of
fingerprints** under Section 4.5. You can ask for a **review by a person** at
support@portfyl.com; we will tell you the result.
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
  e-mail domains; or five accounts with a trial have already been registered
  from the same network (IP) address in the last 30 days;
- (b) **after a broker import or sync:** the same broker account or the same
  transaction history was already used for a trial by another Portfyl account;
  the trial then ends early.

Deleting an account and registering again does not renew the trial. The
account itself is not affected: it stays on the Free plan, your data is kept
and you can order a paid plan at any time. The Service shows that the trial
was withheld or ended early; in case (b) it also shows the reason; in case (a)
we say neutrally that the conditions of Section 4.5 were not met and do not say
which reason applied (we do not reveal the thresholds of the checks, so that
they cannot be circumvented). You can always ask for a **review by a person**;
after we verify your identity we will, on request, tell you which data about
you we process and why the entitlement did not arise. We compare keyed (pseudonymised)
fingerprints, not the raw data; details, retention and how to object or ask
for erasure are in the [Privacy Policy](privacy-policy-en.md), Sections 2, 6
and 7. If you think this is a mistake (for example a shared network), write to
support@portfyl.com. `[[TODO: DirectCase (answer 5) recommends that the landing
page, the pricing page and registration use the same wording as Section 4.3
("10 days of Pro free to try, once per person, no payment card") and not "every
new account gets 10 days"; align the texts in the Service.]]`

4.6 After the trial, or on the Free plan, your data is kept. Items beyond the
Free limits become read-only (as in 4.4) until you subscribe or remove them.

4.7 **Free plan and trial.** On the Free plan and during the trial you have the
same rights as on a paid plan for defective performance (Section 7), for
changes to the Service (Section 13.2) and on termination and retrieval of data
(Section 8.6), except those that presuppose a price paid (price reduction and
refund). On the Free plan and during the trial you may terminate the contract
for a defect even if the defect is minor.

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
plan (Section 5) and **the invitee's withdrawal period** under Section 6.1 (14
days) **has expired** without the invitee having withdrawn or the price paid
having been refunded (for example after deleting the account within the same
period). We grant the reward at the earliest on the day after that period
expires. Registration, the trial or an order that has not been paid do not
create an entitlement. If the invitee withdraws, or we refund the price within
the period, no entitlement arises; a reward that has been granted is therefore
never taken back afterwards.
`[[LAWYER: DirectCase (answer 6, point 6.1) recommends postponing the
entitlement until after the withdrawal period; confirm that a refund after the
period (for example for a defect under Section 7) does not affect a reward that
has arisen. Notes, point 11.]]`

4a.4 **The reward.** If you have no paid subscription when the entitlement
arises, the reward is **1 month of the Pro plan** (30 days), granted as a right
of access to the Service. If you have a paid subscription, the reward is **the
next monthly billing period of your plan free of charge**; later periods are
charged as usual until you cancel. If the subscription ends before the reward
is applied, you get 1 month of the Pro plan instead. Several rewards are applied
one after another, one per billing period. The reward cannot be paid out in
money, transferred to another user or exchanged. The reward is a **bonus** (a
month of Pro free of charge) for meeting the conditions of the program, not a
discount on the price of a plan.
`[[VERIFY before switching on: that Stripe Managed Payments allows a discount on
the next invoice (CHECK 14.3); otherwise change this paragraph.]]`

4a.5 **Limit.** At most **12 referrals per year** are rewarded for one
referrer. `[[TODO: calendar year or the last 12 months; to be filled in from
the W3-a1 report.]]`

4a.6 **No abuse.** You must not refer yourself, create duplicate or sham
accounts, or use the program in a way that breaches Section 10 (including
unsolicited messages). Share the link only as your personal link to copy;
Portfyl does not send e-mails on your behalf and does not offer a contact
import. **Every time you share the link you must say that you get a reward for
the referral.** When sharing the link you must not make false or misleading
statements about the Service. You can report misleading sharing at
support@portfyl.com; we may remove a link whose sharing is misleading. A
referral that we find, or have reasonable grounds to believe, to be abuse, or
where the invitee matches the referrer in the fingerprint comparison under
Section 4.5(b) (the same broker account or the same transaction history), does
not meet the conditions of the program and no reward arises. The rejection is
**not silent**: in the Service you will see, for that referral, that it "did not
meet the conditions", without the reason and without the invitee's personal
data. The invitee's account is not affected and stays fully usable. You can ask
for a **review by a person** at support@portfyl.com; a person, not the
automatic comparison, will decide it.
`[[LAWYER: DirectCase (answer 6, point 6.5) recommends a neutral notice and a
human review (Art. 22 GDPR); confirm the wording of the notice. Depends on task
T4.3 (the "did not meet the conditions" count in the Service, a signal only for
brokers). Notes, point 11.]]`

4a.7 **Privacy.** We do not show the referrer who registered or paid through
their link; they see only summary counts. We do not tell the invitee who
referred them. How personal data is processed in the program is described in
the [Privacy Policy](privacy-policy-en.md).

4a.8 **Changing or ending the program.** We may change, suspend or end the
program only under the procedure in **Section 16**, that is, for the reasons
stated there and with notice by e-mail at least **30 days** in advance. A change
affects only future referrals. **Entitlements that have already arisen are
always honoured**; if the program ends, you will use up the reward or we will
replace it with an equivalent one.
`[[LAWYER: DirectCase (answer 6, point 6.6) recommends subjecting the program to
Section 16; confirm.]]`

## 5. Payments and subscriptions

5.1 **Who is the seller and who takes the payment.** The seller and your
contracting party is the Operator (Section 1). Payments for paid plans are
processed and collected, as payment partner and *merchant of record*, by
**Sold through Link, LLC**, an affiliate of Stripe that provides the service
under the **Link** brand (Stripe Managed Payments) `[[TODO: seat and contact
of Link – address / seat of Sold through Link, LLC and contact as shown in the
buyer terms at checkout]]` (the "**Payment Partner**"). `[[VERIFY: against the
Link / Stripe Managed Payments terms that the statement "Link is not the
seller" is correct]]` The Payment Partner collects the payment, handles
tax and issues receipts for the payment. It is **not the seller** and does not
become a party to the contract for the Service. It handles payment questions
and payment disputes under its buyer terms, which you will see at checkout; it
may also carry out refunds (Section 6.4). **The Operator is responsible for the
Service, its content, defects and withdrawal.** The charge appears on your
statement as `LINK.COM* PORTFYL`. The Operator never sees your card details.

5.2 **Automatic renewal.** A paid subscription is concluded for an indefinite
period with a **monthly** billing period and **renews automatically** for
another month at the same price (Section 5.4) until you cancel it. The price
for the next month is charged at its start. The paid service is made available
immediately after the first payment is made. There is no minimum commitment
period; you can cancel at any time (Section 5.3) with effect from the end of
the month already paid for, and nothing is charged after that.

5.3 You can cancel at any time in your account settings or on the Link
website (link.com), where you manage your orders; the link is also in your
payment receipt. Cancellation takes effect at the end of the period already
paid for; until then you keep paid features. The account then moves to the
Free plan. Cancelling a subscription does not refund the price already paid
for the running period (unless Section 6 on withdrawal, Section 7 on defects or
Sections 5.4, 13.2 and 16 apply). You can also end a subscription at once by deleting the workspace
(Section 8.3).

5.4 The price of a paid plan does not change during the subscription, except
for these reasons: (a) a change in tax law or the VAT rate, or in other charges
set by law; (b) a demonstrable and material increase in the prices of suppliers
the Service depends on (hosting, payment services, market-data licences), which
we pass on in the price at most in proportion to the increase in our costs of
providing the Service; (c) an extension of the scope or content of the plan by
new features, to which the higher price corresponds (a narrowing of the plan is
not a reason to change the price; it is a change to the Service under
Section 13.2). `[[LAWYER: confirm the narrowed reasons (b) and (c) per
DirectCase, answer 4.3: an objective criterion for (b), a change of scope under
(c) rather under Section 13.2.]]` We will notify you of a price change by
e-mail at least **30 days** in advance; the notice states the reason, the new
price in EUR and the date it takes effect. The new price applies only from your next subscription period. If you
disagree, you may cancel without any penalty within 30 days of the notice or
of the change taking effect, whichever is later; we will refund any higher
price already paid for the time after cancellation.

5.5 **Failed payment.** If the payment for the next subscription period
cannot be collected, you keep the paid features for **14 days** (grace
period), during which you can correct your payment details and the payment
can be retried.

The grace period starts on the day we learn that the payment failed (usually
the day of the failed attempt) and lasts 14 days from that day. A further
failed attempt does not extend it or start it again. We will e-mail you about
the failed payment. We charge nothing extra for the grace period; if the
payment is made within it, you pay the price for that period only once, the
subscription continues unchanged and the grace period is cancelled. A later
failed payment starts a new grace period.

If the payment is not made by the end of the grace period, the account **moves
to the Free plan** and we will e-mail you about it. Moving to Free is
performance of the contract, not a change to the Service under Section 13.2.
Your data is kept (as in 4.4 and 4.6) and you can subscribe again at any time.
`[[VERIFY: that Stripe, after its own payment retries, does not end the
subscription earlier than after 14 days; otherwise the account would move to
Free sooner than promised here (CHECK.md).]]`

5.6 **Contract confirmation.** At the latest before the paid features are made
available to you, we will send you a confirmation of the contract by e-mail.
It contains the identity and contact details of the Operator including the
telephone number and e-mail, the plan and the price per billing period
including VAT, information on automatic renewal and on how to cancel the
subscription, information on the right of withdrawal including information on
the button "Withdraw from the contract here" and on where to find it, the model
withdrawal form (all of this in the text of the e-mail itself) and a record of
your express request for the service to start immediately (with date and
time). The version of these terms in force at the time of the order is attached
to the e-mail as a **PDF file**. The Payment Partner sends you the payment
receipt separately. `[[LAWYER: the lawyer is to confirm that a PDF attachment of
the terms in the e-mail is enough for a durable medium (Section 1824a(1) of the
Civil Code, Article 8(7) of Directive 2011/83/EU); DirectCase (answer 1.3)
considers a link alone or a summary risky.]]`

5.7 **Plan not activated.** If the paid plan is not activated after you have
paid, write to support@portfyl.com; we will activate the plan without undue
delay, and if that does not happen you may terminate the contract and we will
refund the full price paid under Section 7.5.

5.8 **Who the paid plans are for.** `[[DECIDE: this whole paragraph; the owner is
considering offering paid plans also in the United Kingdom and the USA (that
would need a UK representative under the UK GDPR and a review of local consumer
law). DirectCase recommendation (answer 10, point 11 of the summary): EU and
EEA only, Article 6(2) of the Rome I Regulation. The paragraph depends on the
app rejecting an order from a country outside the EU/EEA.]]` The paid plans
(Investor and Pro) may be ordered only by consumers resident in a Member State
of the European Union or in the European Economic Area. By ordering you
confirm that you meet this condition. The Free plan and the trial are not
affected.

## 6. Right of withdrawal (consumers)

6.1 **Right of withdrawal.** If you are a consumer, you have the right to
withdraw from the contract for a paid subscription within 14 days without
giving any reason. The period runs from the day the contract is concluded,
that is the day of your first paid order (confirmed by payment). Registration
and the free trial create no obligation to pay. You may end a contract for use
of the Service without a paid plan at any time, free of charge, by deleting
your account (Section 8.3), including in the first 14 days after registration.
The period **ends at the end of the 14th day after the day the contract was
concluded, at 24:00 your local time (for consumers in the Czech Republic,
Europe/Prague time)**. If that day is a Saturday, Sunday or a public holiday at
your place of residence, the period ends at the end of the next working day.

**Immediate start of the service.** We make the paid plan available
immediately after payment because you expressly ask for this when you order
(Section 1824a(3) of the Czech Civil Code). This request has no effect on your
right to withdraw from the contract within 14 days: for a subscription of
indefinite duration the service is not fully performed within 14 days, so the
right does not lapse (Section 1837(a) of the Civil Code).

6.2 **How to withdraw.** You can also exercise your right of withdrawal online
on the *Plans* page of the Service, in the *Your subscription* section. If you
use this online feature, we will send you an acknowledgement of receipt of the
withdrawal on a durable medium (for example by e-mail), including its content
and the date and time of its submission, without undue delay. You see the
information about this button and where to find it also when you order, before
you pay. You may withdraw from the contract in any of these ways:

- **with the button in the Service:** on the *Plans* page, in the *Your
  subscription* section, a visible button **"Withdraw from the contract here"**
  is available throughout the period under Section 6.1 (even if you cancel the
  subscription in the meantime). After using it you fill in or confirm your
  name, the details of the contract you are withdrawing from and the e-mail
  address to which the confirmation will be sent, and you send the withdrawal
  with the button **"Confirm withdrawal from the contract"**. Without undue
  delay we send a confirmation of receipt to that e-mail address, including the
  content of the withdrawal and the date and time it was sent; we send it to
  the e-mail address you give in the statement even if you sign out or delete
  your account in the meantime. The withdrawal is in time if you send it in
  this way before the period expires.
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

6.3 **Effects of withdrawal: refund.** If you withdraw from the contract within
the period, we will refund the price paid **in full**, without undue delay and
at the latest within 14 days of the day on which the Operator or the Payment
Partner receives your withdrawal. This applies even if you have already used
the Service in the meantime: we deduct nothing for the time you used the plan
before withdrawing, even though the law would allow a proportionate deduction
(Section 1834 of the Czech Civil Code). We will use the same means of payment
you used for the payment, unless you expressly agree otherwise; you will not
incur any fees as a result. On withdrawal the subscription ends and the account
moves to the Free plan (your data is kept, as in Section 4.4), unless you
deleted the workspace.
`[[LAWYER: DirectCase (answer 2.3) states that a full refund after use of the
service is compatible with the request for an immediate start (Section 1812(2)
of the Civil Code); the lawyer is to confirm.]]`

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

6.6 **Renewal, plan change and a new order.** An automatic monthly renewal of
the same subscription does not start a new withdrawal period. If you order a
paid plan again after the previous subscription has ended, that is a new
contract and the period in Section 6.1 runs again.

**Moving to a higher plan.** If you order a higher plan during the
subscription, this creates a new contract with its own 14-day period under
Section 6.1, which runs from the day you order the higher plan. If you withdraw
from it within that period, we refund only the payment for the higher plan and
your subscription returns to the original plan; the original subscription does
not end and its period does not change.

**Moving to a lower plan** does not start a new withdrawal period.
`[[LAWYER: the lawyer is to confirm that moving to a higher plan is a new
contract with its own period and that only the payment for the higher plan is
refunded (Section 1834 of the Civil Code; DirectCase, answer 3.5, found no
decision on this). Adjust Sections 6.3 and 8.3a accordingly.]]`

`[[LAWYER: open questions (not to be resolved without a lawyer): (a) confirm
that under the Stripe Managed Payments terms (Link is merchant of record, not
the seller) the Operator is the seller towards the consumer and that the
consumer gets the identity of both; who sends the confirmation of the contract
on a durable medium (Article 8(7) of Directive 2011/83/EU) and how Link
support passes withdrawals on to the Operator; (b) whether the paid
subscription is a "service" (Article 16(a) of the Directive) or "digital content" (Article 16(m)); the press release in case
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
the Service to you. During that time we inform you of the updates, including
security updates, needed to keep the Service in conformity, and we provide
them. If there is a
dispute about whether the Service was in conformity, the burden of proof is on
us.

7.2 Send complaints to support@portfyl.com, describing what does not work,
when it happened and which browser or device you used. We will confirm
receipt by e-mail and resolve the complaint without undue delay, within
**30 days** at the latest. Thirty days is the latest time limit for handling a
complaint; it does not limit our duty to remedy the defect within a reasonable
time, which depending on the nature of the defect may be considerably shorter.

7.3 **Your rights in case of a defect.** You are entitled to have the Service
brought into conformity with the contract free of charge, within a reasonable
time from your notice of the defect and without significant inconvenience to
you, unless this is impossible or would impose disproportionate costs. You are
entitled to a proportionate reduction of the price or to terminate the
contract if (a) bringing the Service into conformity is impossible or
disproportionate, (b) we have not remedied the defect within a reasonable
time, (c) the defect appears despite our attempt to remedy it, (d) the defect
is so serious as to justify an immediate price reduction or termination, or
(e) we have declared, or it is clear, that we will not remedy the defect
within a reasonable time or without significant inconvenience. The price
reduction relates to the period during which the Service was not in
conformity. On a paid plan the contract can be terminated only for a defect
that is not minor; we must prove that the defect is minor. On termination we
will refund the proportionate price for the period the Service was defective
and the price paid for the period after termination.

7.3a **How to terminate.** You terminate the contract by a statement addressed
to us (for example an e-mail to support@portfyl.com); it does not need any
special form. Terminating the contract is not deleting your data: you can
download your data under Section 8.6.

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

7.5 **Refunds.** We will make refunds and price reductions under Sections 7.3,
5.4, 13.2 and 16 without undue delay and at the latest within 14 days of the
day you notify us that you are claiming a price reduction or terminating the
contract, using the same means of payment you used to pay (unless you expressly
agree otherwise) and without any fees; the payment may be made through the
Payment Partner, and the Operator remains responsible for it.

## 8. Your data

8.1 Data you upload to the Service (transactions, notes, portfolios, etc.)
**belongs to you**. You only grant us the permission we need to run the
Service (storage, calculation, display, backup).

8.2 You can **export** your data at any time in your account settings, in a
machine-readable format (JSON, or a ZIP of CSV files). The export contains the data of your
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
your workspace counts as withdrawal from the contract. We refund the price you
paid **in full** (Section 6.3): we retain nothing for the time you used the paid
plan until then and calculate no proportionate part. Example: you paid
EUR 9.99 for a 30-day period and delete your workspace after 4.5 days; we
refund EUR 9.99.

(b) **After the withdrawal period** (including any extension of it under the
law), deleting your workspace or cancelling your
subscription **does not refund the remaining part of the paid period**. If you
want to use paid features until the end of the period you paid for, cancel the
subscription first (Section 5.3); your account stays active and you can delete
it afterwards. Before you delete an account with an active subscription, the
app warns you about this explicitly.

(c) Point (b) does not apply. If you end the contract because of a defect in
the Service (Section 7.3), we refund the proportionate price for the period the
Service was defective and the price paid for the period after termination. If
you end the contract because of a change to the Service, the price or these
terms (Sections 5.4, 13.2 and 16), we refund the proportionate price for the
time after termination. If you end the contract because we did not make the
paid plan available to you (Section 5.7), we refund the full price paid. We
also refund the proportionate price for the time after termination if we close
your account without you having materially breached these terms (Sections 15.2
and 15.3).

(d) Deleting your account is never conditional on payment or on the end of the
paid period; you can exercise your right to erasure of personal data at any
time.

8.4 You are responsible for the accuracy and completeness of the data you
upload. We recommend keeping your original broker statements. This does not
affect your rights if the Service processes data from a supported format
incorrectly.

8.5 Personal data is processed in accordance with the
[Privacy Policy](privacy-policy-en.md).

8.6 **Retrieving your data after the contract ends.** When you stop paying, you
move to the Free plan: the contract continues and your data stays in the Service
until you delete the account yourself (Sections 8.3 and 15.1). Export is free of
charge, also on the Free plan. If we end the contract, we make your data
available for export without hindrance and without undue delay for at least 30
days after the contract ends, in a machine-readable format (JSON, CSV); we then
delete it. If
you cannot sign in to the Service because we blocked your account or ended the
contract, we will send you the export on request to support@portfyl.com. The
export also covers data of features your plan no longer offers. We do not use
the content you uploaded to or created in the Service after the contract ends
for any purpose other than storing it for that period and keeping it in
backups under Section 8.3. We charge nothing for export or for switching
provider.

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
parties. Prices come from Yahoo Finance and are delayed as the exchange delays
them (usually up to 15 minutes; the delay is shown next to the price in the
Service); the Service also caches them for at most 5 minutes. They are not
intended for real-time trading. Exchange rates are refreshed in the Service at
most every 10 minutes and fundamentals at most every hour; the underlying
fundamental data changes as a rule when a company publishes its results
(usually quarterly). These values are an agreed characteristic of the Service.
We are liable under Section 7 for errors we cause when obtaining or processing
the data, and for errors, delay or incompleteness of data beyond what is
described in this Section, even where the error arose at a third party.
`[[VERIFY: the values come from the code (backend/market_data.py,
backend/routers/market.py); check the source delay for every supported exchange
(a longer delay would need separate consent) and state the same values on the
pricing page]]`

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
Service itself. If a broker changes its interface, we will adapt the
connection within a reasonable time; if that is not possible, we proceed under
Section 13.2.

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
or its licensors. The **databases of the Service** are also protected (Section
2(2) of the Copyright Act) and the Operator holds the **rights of a database
maker**.

11.2 For the duration of the contract the Operator grants you a
**non-exclusive, non-transferable and non-sublicensable licence** to use the
Service for your own purposes within the scope and under the conditions of
these terms. The licence ends with the contract. The licence is governed by the provisions of
the Civil Code on licence contracts (Section 2358 et seq.). Users' statutory
rights (for example under Section 66 of the Copyright Act) are not affected.

11.3 Rights to the data you upload remain yours (Section 8.1). No further
rights in the Service pass to you under these terms. The restrictions in
Sections 10.1 and 10.2 apply to third-party market data displayed in the
Service.

`[[LAWYER: DirectCase (answer 10, point 10.5) confirms that Section 46 et seq.
of the Copyright Act was repealed on 1 January 2014 and replaced by Section
2358 et seq. of the Civil Code, and that Section 2389a(2) of the Civil Code
also applies to the contract for use of the Service; confirm the references and
the reference to the database (Section 2(2) of the Copyright Act).]]`

## 12. Feedback

You send us ideas, comments and suggestions for improving the Service
voluntarily. We may use them freely and without remuneration, and, where they
are protected by copyright, you grant us a non-exclusive, royalty-free
licence to do so; we are, however, not obliged to use them or to respond.

## 13. Availability and changes

13.1 We aim to keep the Service available at all times but **do not
guarantee** any particular level of availability. The Service may be
temporarily unavailable because of maintenance, updates or supplier outages.
This does not affect your statutory rights for defects (Section 7). An
interruption of the Service that is more than negligible or that recurs is a
defect of the Service under Section 7.

13.2 We continuously develop the Service and may change features only for
these valid reasons: (a) security of the Service; (b) requirements of law or a
decision of a public authority; (c) adaptation to a new technical environment
(for example a new browser or device version) or to a larger number of users;
(d) a change, restriction or end of the data, interfaces or terms of third
parties the Service depends on (in particular brokers, market-data providers,
payment services and sign-in). We make changes at no extra cost to you.
`[[LAWYER: DirectCase (answer 4, point 4.6) asks to narrow "other serious
operational reasons" to a specific list; confirm that the list (a) to (d) is
enough as a "fair reason" under Section 2389q of the Civil Code.]]`
Updates needed to keep the Service in conformity with the contract, including
security updates, are not a change under this paragraph. If a change negatively
affects your access to or use of the Service more than minimally, we will tell
you at least 30 days in advance by e-mail; the notice will describe what
changes and when, and will inform you of your right to terminate the contract
or instead keep the Service in its original form. You may then terminate the
contract without any penalty within 30 days of the notice or of the change,
whichever is later, and we will refund the proportionate price for the time
after termination; where technically possible, you may **instead** keep the
Service unchanged and at no additional cost, in which case you do not have the
right to terminate under this paragraph. We will announce other changes, which
do not worsen your use more than minimally, clearly in the Service or in the
release notes.

## 14. Liability

14.1 We are not liable for investment or other decisions you make based on
data in the Service, or for losses resulting from them, unless the damage
was caused by a breach of our obligations.

14.2 Data from brokers and market-data providers comes from third parties. We
are liable to a consumer under Section 7 for their errors, delay or
incompleteness to the extent that they exceed the level described in
Section 9.3 or what can reasonably be expected of a service of this kind; it
makes no difference that a third party caused the error. If you act as a
business, we are not liable for errors in data that we cannot influence, unless
we took the data over or processed it incorrectly.

14.3 If you act as a business, our total liability for damage is limited to
the amount you paid us in the previous 12 months, but at least **EUR 250**
`[[DECIDE: the owner confirms the amount of the minimum cap; DirectCase (answer
10, point 10.4) recommends EUR 120 or EUR 250, and an amount below EUR 100 easily
meets an objection of disproportion]]`. The cap does not apply to rights for
defective performance (price reduction, refund; Section 7). If you are a
consumer, we are liable to the extent provided by law and this limit does not
apply to you.

14.4 Nothing in these terms excludes or limits liability for damage caused
intentionally or by gross negligence, liability for harm to a person's natural
rights (Section 2898 of the Civil Code), or a consumer's statutory rights, in
particular rights for defects (Section 7) and the right of withdrawal
(Section 6).

`[[LAWYER: DirectCase (answer 10, point 10.4) confirms that a cap cannot be
introduced against a consumer (Section 1814(1)(a) and Section 1812(2) of the
Civil Code), so only the statute applies to consumers. Against a business that
is the weaker party to a contract of adhesion (Sections 1799 and 1800), a cap
may be ineffective for ordinary negligence; confirm.]]`

## 15. Termination

15.1 You can close your account at any time in your account settings.
Closing the account means deleting the account and data, which is
**immediate and irreversible** (Section 8.3); we recommend exporting your
data first (Section 8.2). If you have a paid subscription, it ends at once
on deletion; whether the price paid is refunded is governed by Section 8.3a
(in full within the period in Section 6.1, afterwards not,
with the exceptions in Section 8.3a(c)) and Section 6.

15.2 We may suspend or close your account if you materially breach these
terms (especially Section 10) or where security or the law requires it.
Except in urgent cases we will warn you first. We will refund any unused
part of the paid period, unless we closed the account because of your material
breach of these terms. Even then, we let you export your data under Section
8.6, unless that would breach the law or an order of a public authority. If we
suspend an account or restrict its features without you having materially
breached these terms, we will reduce the price proportionately for the period
of the suspension (by refunding it or extending the period); if the suspension
lasts unreasonably long, you may terminate the contract and we will refund the
price for the time after termination. We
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

17.1 All communication is handled at **support@portfyl.com** in Czech or
English. This address is the **single point of contact** under Regulation (EU)
2022/2065 (Digital Services Act) for the **authorities** of the Member States,
the European Commission and the European Board for Digital Services (Article
11) and for the **users** of the Service (Article 12). The languages of
communication are **Czech and English**.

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

*Note to the form: You can also exercise your right of withdrawal online on the
Plans page of the Service, in the Your subscription section (the button
"Withdraw from the contract here"). If you use this online feature, we will
send you an acknowledgement of receipt of the withdrawal on a durable medium
(for example by e-mail), including its content and the date and time of its
submission, without undue delay.*

**Withdrawal from the contract**

- To: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czech Republic, e-mail
  support@portfyl.com
- I hereby give notice that I withdraw from my contract for the provision of
  the following service: paid subscription to the Portfyl service (plan:
  ……………)
- Ordered on: ……………
- Name of consumer: ……………
- Address of consumer: ……………
- Portfyl account e-mail (optional; to help us find the order): ……………
- Date: ……………
- Signature of consumer (only if this form is notified on paper): ……………

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]]
