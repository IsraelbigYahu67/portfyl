import { api } from "../api";

// Read-only operator panel (backend/routers/admin.py, cloud edition only).
// GET only; the server answers 404 to anyone who is not on the allowlist.
export const fetchAdminOverview = () => api.get("/admin/overview").then((r) => r.data);
export const fetchAdminHealth = () => api.get("/admin/health").then((r) => r.data);
export const fetchAdminFirstValue = () => api.get("/admin/first-value").then((r) => r.data);
export const fetchAdminUsers = (page, pageSize) =>
  api.get("/admin/users", { params: { page, page_size: pageSize } }).then((r) => r.data);
