import { useId } from "react";

import { useT } from "../../i18n/I18nProvider";


// The explicit request to start the subscription immediately (EU Directive
// 2011/83, Art. 8(8) and Annex I A point 6): an unticked checkbox whose text
// also says that a withdrawal within 14 days costs a proportionate part of the
// price. Below it, where the withdrawal button is (Art. 6(1)(h)). Controlled:
// the page owns `checked` and only orders while it is true.
export default function ImmediateStartConsent({ checked, onChange }) {
  const t = useT();
  const id = useId();
  const infoId = `${id}-withdrawal`;

  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="flex cursor-pointer items-start gap-3">
        <input
          id={id}
          type="checkbox"
          checked={checked}
          onChange={(event) => onChange(event.target.checked)}
          aria-describedby={infoId}
          className="mt-0.5 h-4 w-4 accent-brand"
        />
        <span className="text-sm">
          {t("I want my subscription to start immediately after payment. I understand that if I withdraw from the contract within 14 days, I will pay a proportionate part of the price for the time I used the subscription (Article 6.3 of the Terms), and Portfyl will refund the rest. I understand that my right of withdrawal would only be lost once the service has been fully provided, which for a monthly subscription does not happen within 14 days.")}
        </span>
      </label>
      <p id={infoId} className="financial-meta pl-7">
        {t("You can withdraw from the contract within 14 days using the “{button}” button in the “Your subscription” overview at the top of the Plans page.", {
          button: t("Withdraw from the contract here"),
        })}
      </p>
    </div>
  );
}
