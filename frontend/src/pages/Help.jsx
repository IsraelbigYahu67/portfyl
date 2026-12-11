import { Link } from "react-router-dom";
import { Mail } from "lucide-react";
import { useT } from "../i18n/I18nProvider";
import FeedbackForm from "../components/FeedbackForm";
import { SUPPORT_EMAIL, SUPPORT_RESPONSE_BUSINESS_DAYS, supportMailto } from "../lib/support";

// Help & contact: a mailto link plus the in-app feedback form. The address and the promised
// response time come from lib/support.js.
export default function Help() {
  const t = useT();
  const mailto = supportMailto({
    subject: t("Portfyl support"),
    body: [
      t("What I was doing:"),
      "",
      t("What I expected:"),
      "",
      t("What happened instead:"),
      "",
      t("Page or portfolio:"),
      "",
      t("Device and browser:"),
      "",
    ].join("\n"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">{t("Help & contact")}</h1>
        <p className="mt-1 text-sm text-muted">{t("A question, a problem or an idea? Write to us and a person will read it.")}</p>
      </div>

      <section aria-labelledby="help-contact" className="card space-y-3">
        <h2 id="help-contact" className="text-base font-semibold">{t("Write to us")}</h2>
        <p className="text-sm">
          <a href={`mailto:${SUPPORT_EMAIL}`} className="font-medium text-brand underline underline-offset-2 hover:text-brand-hover">{SUPPORT_EMAIL}</a>
        </p>
        <p className="text-sm text-muted">{t("We usually reply within {days} business days.", { days: SUPPORT_RESPONSE_BUSINESS_DAYS })} {t("Ideally we get back to you within 48 hours.")}</p>
        <a href={mailto} className="btn-primary inline-flex min-h-[44px] items-center gap-2 text-sm md:min-h-0">
          <Mail size={14} aria-hidden="true" />
          {t("Write an e-mail")}
        </a>
      </section>

      <section aria-labelledby="help-include" className="card space-y-3">
        <h2 id="help-include" className="text-base font-semibold">{t("What to include in your message")}</h2>
        <p className="text-sm text-muted">{t("The more we know, the faster we can help.")}</p>
        <ul className="list-disc space-y-1 pl-5 text-sm">
          <li>{t("What you were doing and what you expected to happen.")}</li>
          <li>{t("What happened instead, with the exact wording of any error message.")}</li>
          <li>{t("The page you were on and, if it is about one portfolio, its name or broker.")}</li>
          <li>{t("Your device and browser, for example iPhone and Safari.")}</li>
          <li>{t("A screenshot, if you can.")}</li>
        </ul>
        <p className="text-sm text-muted">{t("Never send your password, broker login or API keys. We will never ask for them.")}</p>
      </section>

      <FeedbackForm />

      <section aria-labelledby="help-legal" className="card space-y-3">
        <h2 id="help-legal" className="text-base font-semibold">{t("Your data and our terms")}</h2>
        <p className="text-sm text-muted">{t("How we handle your data and what applies between us:")}</p>
        <ul className="space-y-1 text-sm">
          <li><Link to="/privacy" className="font-medium text-brand underline underline-offset-2 hover:text-brand-hover">{t("Privacy policy")}</Link></li>
          <li><Link to="/terms" className="font-medium text-brand underline underline-offset-2 hover:text-brand-hover">{t("Terms of service")}</Link></li>
        </ul>
      </section>
    </div>
  );
}
