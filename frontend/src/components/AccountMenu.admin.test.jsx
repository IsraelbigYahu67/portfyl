import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AccountMenu from "./AccountMenu";

const state = vi.hoisted(() => ({ user: null, adminEdition: true }));

vi.mock("@edition-manifest", () => ({
  get EDITION_ADMIN() {
    return state.adminEdition;
  },
}));
vi.mock("../auth/AuthProvider", () => ({
  useAuth: () => ({ user: state.user, logout: vi.fn(), logoutAll: vi.fn() }),
}));

function openMenu() {
  render(
    <MemoryRouter>
      <AccountMenu />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("button", { name: /Account menu/ }));
}

beforeEach(() => {
  state.user = { email: "boss@example.com" };
  state.adminEdition = true;
});

describe("AccountMenu admin entry", () => {
  it("is shown when the edition has the panel and the server says is_admin", () => {
    state.user = { email: "boss@example.com", is_admin: true };
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Admin" })).toHaveAttribute("href", "/admin");
  });

  it("is hidden for a normal user", () => {
    state.user = { email: "user@example.com", is_admin: false };
    openMenu();
    expect(screen.queryByRole("menuitem", { name: "Admin" })).not.toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Log out" })).toBeInTheDocument();
  });

  it("is hidden when the field is missing", () => {
    openMenu();
    expect(screen.queryByRole("menuitem", { name: "Admin" })).not.toBeInTheDocument();
  });

  it("is hidden in an edition without the panel, whatever the server says", () => {
    state.adminEdition = false;
    state.user = { email: "boss@example.com", is_admin: true };
    openMenu();
    expect(screen.queryByRole("menuitem", { name: "Admin" })).not.toBeInTheDocument();
  });
});
