import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { SUPPORT_EMAIL, SUPPORT_RESPONSE_BUSINESS_DAYS } from "../lib/support";
import Help from "./Help";

const renderHelp = () => render(<MemoryRouter><Help /></MemoryRouter>);

describe("Help & contact page", () => {
  it("shows a heading, the support address as a mailto link and the response time", () => {
    renderHelp();
    expect(screen.getByRole("heading", { level: 1, name: "Help & contact" })).toBeInTheDocument();
    const mail = screen.getAllByRole("link", { name: new RegExp(SUPPORT_EMAIL) })[0];
    expect(mail.getAttribute("href")).toMatch(/^mailto:support@portfyl\.com/);
    expect(screen.getByText(new RegExp(`within ${SUPPORT_RESPONSE_BUSINESS_DAYS} business days`))).toBeInTheDocument();
  });

  it("tells the user what to include in a message", () => {
    renderHelp();
    expect(screen.getByRole("heading", { name: "What to include in your message" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem").length).toBeGreaterThanOrEqual(4);
  });

  it("links the privacy and terms pages", () => {
    renderHelp();
    expect(screen.getByRole("link", { name: "Privacy policy" })).toHaveAttribute("href", "/privacy");
    expect(screen.getByRole("link", { name: "Terms of service" })).toHaveAttribute("href", "/terms");
  });

  it("offers the in-app feedback form", () => {
    const { container } = renderHelp();
    expect(screen.getByRole("heading", { name: "Send feedback" })).toBeInTheDocument();
    expect(container.querySelectorAll("form")).toHaveLength(1);
  });
});
