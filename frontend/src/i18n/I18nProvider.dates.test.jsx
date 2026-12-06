import { act, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { I18nProvider, useI18n } from "./I18nProvider";
import { formatShortDate, setDateLanguage } from "../lib/format";

afterEach(() => {
  localStorage.clear();
  setDateLanguage("en");
});

function Date15() {
  const { setLanguage } = useI18n();
  return (
    <>
      <p data-testid="date">{formatShortDate("2025-10-15")}</p>
      <button onClick={() => setLanguage("de")}>de</button>
    </>
  );
}

describe("I18nProvider and dates", () => {
  it("renders the very first paint with dates in the app language", async () => {
    render(<I18nProvider initial="cs"><Date15 /></I18nProvider>);
    await waitFor(() => expect(screen.getByTestId("date")).toHaveTextContent("15. 10."));
  });

  it("switches the date format when the language changes", async () => {
    render(<I18nProvider initial="en"><Date15 /></I18nProvider>);
    expect(screen.getByTestId("date")).toHaveTextContent("Oct 15");
    await act(async () => screen.getByText("de").click());
    await waitFor(() => expect(screen.getByTestId("date")).toHaveTextContent("15. Okt."));
  });
});
