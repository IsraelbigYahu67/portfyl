import { fireEvent, render, screen } from "@testing-library/react";

import { authErrorField } from "../../auth/fieldErrors";
import { FormField, PasswordField } from "./FormField";

describe("PasswordField", () => {
  it("hides the password until the toggle is pressed, and hides it again", () => {
    render(<PasswordField id="pw" label="Password" value="secret" onChange={() => {}} />);
    const input = screen.getByLabelText("Password");
    const toggle = screen.getByRole("button", { name: "Show password" });

    expect(input).toHaveAttribute("type", "password");
    expect(toggle).toHaveAttribute("aria-pressed", "false");

    fireEvent.click(toggle);
    expect(input).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: "Hide password" })).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(screen.getByRole("button", { name: "Hide password" }));
    expect(input).toHaveAttribute("type", "password");
  });

  it("the toggle never submits the form", () => {
    const onSubmit = vi.fn((event) => event.preventDefault());
    render(
      <form onSubmit={onSubmit}>
        <PasswordField id="pw" label="Password" value="" onChange={() => {}} />
      </form>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Show password" }));

    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("marks the input invalid and ties it to its message", () => {
    render(<PasswordField id="pw" label="Password" error="Too short." value="" onChange={() => {}} />);
    const input = screen.getByLabelText("Password");

    expect(input).toHaveAttribute("aria-invalid", "true");
    const message = screen.getByRole("alert");
    expect(message).toHaveTextContent("Too short.");
    expect(input.getAttribute("aria-describedby")).toBe(message.id);
  });

  it("has no aria-invalid and no message without an error", () => {
    render(<PasswordField id="pw" label="Password" value="" onChange={() => {}} />);

    expect(screen.getByLabelText("Password")).not.toHaveAttribute("aria-invalid");
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("FormField", () => {
  it("shows an error at the field", () => {
    render(<FormField id="mail" label="E-mail" type="email" error="Enter a valid e-mail address." value="" onChange={() => {}} />);

    const input = screen.getByLabelText("E-mail");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input.getAttribute("aria-describedby")).toBe(screen.getByRole("alert").id);
  });
});

describe("authErrorField", () => {
  it("assigns field errors and leaves attempt-level ones to the form", () => {
    expect(authErrorField({ code: "auth/invalid-email" })).toBe("email");
    expect(authErrorField({ code: "auth/email-already-in-use" })).toBe("email");
    expect(authErrorField({ code: "auth/weak-password" })).toBe("password");
    expect(authErrorField({ code: "auth/invalid-credential" })).toBeNull();
    expect(authErrorField({ code: "auth/network-request-failed" })).toBeNull();
    expect(authErrorField(null)).toBeNull();
  });
});
