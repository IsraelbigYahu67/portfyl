import { act, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { CHANGELOG, markChangelogSeen } from "../../lib/changelog";
import ChangelogDot from "./ChangelogDot";

describe("ChangelogDot", () => {
  beforeEach(() => localStorage.clear());

  it("shows while there are unseen entries and disappears once they are seen", () => {
    render(<ChangelogDot />);
    expect(screen.getByRole("img", { name: "New" })).toBeInTheDocument();
    act(() => markChangelogSeen(CHANGELOG));
    expect(screen.queryByRole("img", { name: "New" })).toBeNull();
  });

  it("renders nothing when everything has been seen", () => {
    markChangelogSeen(CHANGELOG);
    const { container } = render(<ChangelogDot />);
    expect(container).toBeEmptyDOMElement();
  });
});
