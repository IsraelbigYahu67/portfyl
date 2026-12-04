import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import TaxReport from "./TaxReport";

const localApi = vi.hoisted(() => ({ fetchTaxReport: vi.fn() }));
vi.mock("../editions/localApi", () => localApi);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => ({
    isCombined: true,
    activePortfolios: [{ id: "p-1", name: "Main" }, { id: "p-2", name: "Side" }],
    setCurrentId: vi.fn(),
  }),
}));

it("tax report shows the notice and fetches nothing when combined", () => {
  const client = new QueryClient();
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter><TaxReport /></MemoryRouter>
    </QueryClientProvider>,
  );
  expect(screen.getByRole("heading", { name: "Tax Report" })).toBeInTheDocument();
  expect(screen.getByText("This page works with one portfolio.")).toBeInTheDocument();
  expect(localApi.fetchTaxReport).not.toHaveBeenCalled();
});
