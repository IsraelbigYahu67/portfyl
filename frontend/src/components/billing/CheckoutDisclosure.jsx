import { rich, useT } from "../../i18n/I18nProvider";


function euro(cents) {
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: cents === 0 ? 0 : 2,
  }).format(cents / 100);
}


// What the person must be told before paying (EU Directive 2011/83, Art. 8(2),
// and the payment provider's terms, section 3.2): the monthly price with VAT,
// that it renews by itself at the same price until cancelled, how to cancel,
// that there is no minimum term, how it is paid, and the Terms. Shown right
// above each order button, so it is read before the button is pressed. Shared
// by the Plans page and the onboarding checkout; it must not import the API
// client (the onboarding preview's import-graph guard).
//   planName    the plan being ordered, e.g. "Investor"
//   priceCents  monthly price in euro cents, VAT included
//   legalLang   "cs" or "en": the language of the Terms the link opens
export default function CheckoutDisclosure({ planName, priceCents, legalLang }) {
  const t = useT();
  return (
    <div className="financial-meta mt-6 space-y-1">
      <p>
        {t("{plan}: {price} per month, VAT included. The subscription renews automatically every month at the same price until you cancel it (at any time on the Plans page, effective at the end of the paid month). There is no minimum commitment period. You pay by card through Link.", {
          plan: planName,
          price: euro(priceCents),
        })}
      </p>
      <p>
        {rich(t("The <terms>Terms of Service</terms> apply to your order."), {
          terms: (words) => (
            <a href={`/terms?lang=${legalLang}`} target="_blank" rel="noreferrer" className="text-brand hover:underline">
              {words}
            </a>
          ),
        })}
      </p>
    </div>
  );
}
