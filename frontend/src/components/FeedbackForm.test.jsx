import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import FeedbackForm, { FEEDBACK_MESSAGE_MAX_LENGTH } from "./FeedbackForm";

const api = vi.hoisted(() => ({ sendFeedback: vi.fn() }));
vi.mock("../api", () => api);

function renderForm(path = "/help") {
  return render(<MemoryRouter initialEntries={[path]}><FeedbackForm /></MemoryRouter>);
}

const textbox = () => screen.getByRole("textbox", { name: "Your message" });
const send = () => screen.getByRole("button", { name: "Send feedback" });

function choose(value) {
  fireEvent.click(screen.getByRole("combobox", { name: "Category" }));
  fireEvent.click(document.querySelector(`[role="option"][data-value="${value}"]`));
}

describe("FeedbackForm", () => {
  beforeEach(() => {
    api.sendFeedback.mockReset();
    api.sendFeedback.mockResolvedValue({ ok: true, public_id: "7a1c1d26-9e0c-4d57-93f6-6f1e0f6b7b11" });
  });

  it("has a heading, a category select, a message box and a visible privacy notice", () => {
    renderForm();
    expect(screen.getByRole("heading", { name: "Send feedback" })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Category" })).toBeInTheDocument();
    expect(textbox()).toBeInTheDocument();
    expect(screen.getByText(/Do not include personal or financial account details/)).toBeVisible();
  });

  it("limits the message and counts the characters", () => {
    renderForm();
    expect(textbox()).toHaveAttribute("maxlength", String(FEEDBACK_MESSAGE_MAX_LENGTH));
    expect(screen.getByText(`0 / ${FEEDBACK_MESSAGE_MAX_LENGTH}`)).toBeInTheDocument();
    fireEvent.change(textbox(), { target: { value: "Hello" } });
    expect(screen.getByText(`5 / ${FEEDBACK_MESSAGE_MAX_LENGTH}`)).toBeInTheDocument();
  });

  it("cannot be sent while the message is empty or only spaces", () => {
    renderForm();
    expect(send()).toBeDisabled();
    fireEvent.change(textbox(), { target: { value: "   " } });
    expect(send()).toBeDisabled();
    fireEvent.change(textbox(), { target: { value: "Hi" } });
    expect(send()).toBeEnabled();
  });

  it("sends the category, the message and the current page, then confirms and clears", async () => {
    renderForm("/dashboard");
    choose("bug");
    fireEvent.change(textbox(), { target: { value: "  The chart is empty  " } });
    fireEvent.click(send());

    await waitFor(() => expect(api.sendFeedback).toHaveBeenCalledTimes(1));
    expect(api.sendFeedback).toHaveBeenCalledWith({
      category: "bug",
      message: "The chart is empty",
      page_path: "/dashboard",
    });
    expect(await screen.findByRole("status")).toHaveTextContent("Thank you! Your feedback was sent.");
    expect(textbox()).toHaveValue("");
  });

  it("defaults to the Idea category", async () => {
    renderForm();
    fireEvent.change(textbox(), { target: { value: "More charts please" } });
    fireEvent.click(send());
    await waitFor(() => expect(api.sendFeedback).toHaveBeenCalled());
    expect(api.sendFeedback.mock.calls[0][0].category).toBe("idea");
  });

  it("disables the button while sending so a double click sends once", async () => {
    let finish;
    api.sendFeedback.mockReturnValue(new Promise((resolve) => { finish = resolve; }));
    renderForm();
    fireEvent.change(textbox(), { target: { value: "Once" } });
    fireEvent.click(send());
    expect(screen.getByRole("button", { name: "Sending..." })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Sending..." }));
    expect(api.sendFeedback).toHaveBeenCalledTimes(1);
    finish({ ok: true, public_id: "x" });
    expect(await screen.findByRole("status")).toBeInTheDocument();
  });

  it("keeps the text and shows an error when sending fails", async () => {
    api.sendFeedback.mockRejectedValue({ response: { status: 500, data: {} } });
    renderForm();
    fireEvent.change(textbox(), { target: { value: "Keep me" } });
    fireEvent.click(send());
    expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't send your feedback. Please try again.");
    expect(textbox()).toHaveValue("Keep me");
    expect(screen.queryByRole("status")).toBeNull();
    expect(send()).toBeEnabled();
  });

  it("explains the rate limit", async () => {
    api.sendFeedback.mockRejectedValue({ response: { status: 429, data: { code: "rate_limit_exceeded" } } });
    renderForm();
    fireEvent.change(textbox(), { target: { value: "Again" } });
    fireEvent.click(send());
    expect(await screen.findByRole("alert")).toHaveTextContent("You have sent several messages recently. Please try again later.");
  });

  it("asks to check the message when the server rejects it", async () => {
    api.sendFeedback.mockRejectedValue({ response: { status: 422, data: {} } });
    renderForm();
    fireEvent.change(textbox(), { target: { value: "Bad\u0000" } });
    fireEvent.click(send());
    expect(await screen.findByRole("alert")).toHaveTextContent("Please check your message and try again.");
  });

  it("shows the message as plain text, never as markup", async () => {
    const { container } = renderForm();
    fireEvent.change(textbox(), { target: { value: "<img src=x onerror=alert(1)>" } });
    expect(container.querySelector("img")).toBeNull();
    expect(textbox()).toHaveValue("<img src=x onerror=alert(1)>");
  });

  it("clears an old confirmation when the user starts a new message", async () => {
    renderForm();
    fireEvent.change(textbox(), { target: { value: "First" } });
    fireEvent.click(send());
    await screen.findByRole("status");
    fireEvent.change(textbox(), { target: { value: "Second" } });
    expect(screen.queryByRole("status")).toBeNull();
  });
});
