import { render, screen } from "@testing-library/react";
import LandingFooter from "./LandingFooter";
import AnalyticsProvider from "../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../analytics/analyticsClient";
import { COPY } from "../../pages/welcomeCopy";
import { HAS_PUBLIC_HOME } from "../../lib/routes";

function renderFooter(language) {
  const adapter = createMemoryAdapter();
  return render(
    <AnalyticsProvider initialConsent="pending" adapterFactory={() => adapter}>
      <LandingFooter copy={COPY[language]} language={language} />
    </AnalyticsProvider>,
  );
}

// The help centre is a public cloud page and exists in Czech only.
it("links the Czech help centre from the Czech footer in the cloud edition only", () => {
  renderFooter("cs");
  const link = screen.queryByRole("link", { name: COPY.cs.footer.help });
  if (HAS_PUBLIC_HOME) expect(link).toHaveAttribute("href", "/napoveda/");
  else expect(link).not.toBeInTheDocument();
});

it("shows no help centre link in the English footer, which has no articles to link", () => {
  renderFooter("en");
  expect(screen.queryByRole("link", { name: /help|nápověda/i })).not.toBeInTheDocument();
});
