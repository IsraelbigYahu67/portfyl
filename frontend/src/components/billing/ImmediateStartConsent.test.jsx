import { useState } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import ImmediateStartConsent from "./ImmediateStartConsent";

function Harness({ onChange = () => {} }) {
  const [checked, setChecked] = useState(false);
  return (
    <ImmediateStartConsent
      checked={checked}
      onChange={(next) => {
        setChecked(next);
        onChange(next);
      }}
    />
  );
}

describe("ImmediateStartConsent", () => {
  it("is unticked by default and reports the user's choice", () => {
    const onChange = vi.fn();
    render(<Harness onChange={onChange} />);

    const box = screen.getByRole("checkbox", { name: /start immediately after payment/i });
    expect(box).not.toBeChecked();
    fireEvent.click(box);
    expect(onChange).toHaveBeenCalledWith(true);
    expect(box).toBeChecked();
  });

  it("states the full refund and the loss of the right", () => {
    render(<Harness />);

    const label = screen.getByRole("checkbox").closest("label");
    expect(label).toHaveTextContent("Portfyl will refund the full amount I paid.");
    expect(label).toHaveTextContent("my right of withdrawal would only be lost once the service has been fully provided");
  });

  it("says where the withdrawal button is", () => {
    render(<Harness />);

    expect(screen.getByText(/“Withdraw from the contract here” button in the “Your subscription” overview/)).toBeInTheDocument();
  });
});
