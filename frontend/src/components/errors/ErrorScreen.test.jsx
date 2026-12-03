import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { Compass } from "lucide-react";

import ErrorScreen from "./ErrorScreen";

describe("ErrorScreen", () => {
  it("shows the code, title, description and both kinds of action", () => {
    const onRetry = vi.fn();
    render(
      <ErrorScreen
        icon={Compass}
        code="404"
        title="This page does not exist"
        description="Check the address."
        actions={[
          { label: "Try again", onClick: onRetry, primary: true },
          { label: "Home", href: "/" },
        ]}
      />,
    );
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("404")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "This page does not exist" })).toBeInTheDocument();
    expect(screen.getByText("Check the address.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledOnce();
    expect(screen.getByRole("link", { name: "Home" })).toHaveAttribute("href", "/");
  });

  it("fills the screen only when asked", () => {
    const { container, rerender } = render(<ErrorScreen title="Oops" />);
    expect(container.querySelector("main")).toBeNull();
    rerender(<ErrorScreen title="Oops" fullScreen />);
    expect(container.querySelector("main")).not.toBeNull();
  });
});
