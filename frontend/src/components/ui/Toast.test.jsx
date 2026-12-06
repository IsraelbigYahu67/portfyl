import { fireEvent, render, screen } from "@testing-library/react";

import { ToastProvider, useToast } from "./Toast";

function Trigger({ onUndo }) {
  const toast = useToast();
  return (
    <>
      <button type="button" onClick={() => toast.success("Deleted", { duration: 0, action: { label: "Undo", onClick: onUndo } })}>
        with action
      </button>
      <button type="button" onClick={() => toast.success("Saved", { duration: 0 })}>
        plain
      </button>
    </>
  );
}

function mount(onUndo = vi.fn()) {
  render(
    <ToastProvider>
      <Trigger onUndo={onUndo} />
    </ToastProvider>,
  );
  return onUndo;
}

describe("Toast action", () => {
  it("shows the action button, closes the toast and runs the callback when pressed", () => {
    const onUndo = mount();
    fireEvent.click(screen.getByText("with action"));

    fireEvent.click(screen.getByRole("button", { name: "Undo" }));

    expect(onUndo).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("Deleted")).toBeNull();
  });

  it("has no action button on a plain toast", () => {
    mount();
    fireEvent.click(screen.getByText("plain"));

    expect(screen.getByText("Saved")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Undo" })).toBeNull();
  });
});
