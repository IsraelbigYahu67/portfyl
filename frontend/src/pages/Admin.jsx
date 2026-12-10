import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, ShieldCheck, Timer, Users } from "lucide-react";

import {
  fetchAdminFirstValue,
  fetchAdminHealth,
  fetchAdminOverview,
  fetchAdminUsers,
} from "../admin/adminApi";
import { useAuth } from "../auth/AuthProvider";
import { Badge, Card, ErrorState, SectionHeader, Skeleton } from "../components/ui";
import NotFound from "./NotFound";

// Internal operator tool: English only on purpose (not part of the translated
// product), read-only, cloud manifest only (editions/cloud.jsx). The server is
// the gate: anyone off the allowlist gets 404 and this page then shows the
// ordinary "not found" screen. Every view is written to the audit log.
const PAGE_SIZE = 25;
const STATUS_TONE = { ok: "gain", stale: "warn", missing: "loss", degraded: "loss", unknown: "neutral", disabled: "neutral", error: "loss" };

const queryOptions = { retry: false, refetchOnWindowFocus: false, staleTime: 30_000 };
const isNotFound = (error) => error?.response?.status === 404;

const formatDate = (iso) => (iso ? new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "—");
const formatHours = (hours) => (hours == null ? "—" : `${hours} h`);

function Panel({ icon, title, query, children }) {
  return (
    <Card>
      <SectionHeader icon={icon}>{title}</SectionHeader>
      {query.isLoading ? (
        <div role="status" aria-label={`Loading ${title}`}><Skeleton h="6rem" /></div>
      ) : query.isError ? (
        <ErrorState message="Could not load this section." onRetry={() => query.refetch()} />
      ) : (
        children(query.data)
      )}
    </Card>
  );
}

function Stat({ label, value }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="eyebrow">{label}</dt>
      <dd className="financial-data font-display text-2xl font-bold tracking-tight">{value}</dd>
    </div>
  );
}

function StatusBadge({ status }) {
  return <Badge tone={STATUS_TONE[status] ?? "neutral"}>{status}</Badge>;
}

function Overview({ data }) {
  const { users, workspaces, plans, trials } = data;
  return (
    <>
      <dl className="grid grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-5">
        <Stat label="Users" value={users.total} />
        <Stat label="New, 7 days" value={users.new_7d} />
        <Stat label="New, 30 days" value={users.new_30d} />
        <Stat label="Workspaces" value={workspaces.total} />
        <Stat label="Trials active" value={trials.active} />
      </dl>
      {workspaces.truncated && <p className="mt-4 text-sm text-muted">Figures cover only the first workspaces (safety cap).</p>}
      <div className="mt-6 grid gap-6 sm:grid-cols-3">
        <div>
          <h3 className="eyebrow mb-2">Plan</h3>
          <ul className="text-sm">
            {Object.entries(plans.distribution).map(([plan, count]) => (
              <li key={plan} className="flex justify-between py-1"><span className="capitalize">{plan}</span><span className="financial-data">{count}</span></li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="eyebrow mb-2">Plan source</h3>
          <ul className="text-sm">
            {Object.entries(plans.sources).map(([source, count]) => (
              <li key={source} className="flex justify-between py-1"><span>{source}</span><span className="financial-data">{count}</span></li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="eyebrow mb-2">Subscription status</h3>
          {Object.keys(plans.subscription_status).length === 0 ? (
            <p className="text-sm text-muted">No subscriptions.</p>
          ) : (
            <ul className="text-sm">
              {Object.entries(plans.subscription_status).map(([status, count]) => (
                <li key={status} className="flex justify-between py-1"><span>{status}</span><span className="financial-data">{count}</span></li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}

function FirstValue({ data }) {
  return (
    <>
      <p className="mb-4 text-sm text-muted">{data.definition}</p>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="eyebrow text-left">
              <th className="py-2 pr-4">Created in the last</th>
              <th className="py-2 pr-4 text-right">Cohort</th>
              <th className="py-2 pr-4 text-right">Reached</th>
              <th className="py-2 pr-4 text-right">Never</th>
              <th className="py-2 pr-4 text-right">Median</th>
              <th className="py-2 text-right">p90</th>
            </tr>
          </thead>
          <tbody>
            {data.windows.map((w) => (
              <tr key={w.window_days} className="border-t border-hairline">
                <td className="py-2 pr-4">{w.window_days} days</td>
                <td className="py-2 pr-4 text-right financial-data">{w.cohort}</td>
                <td className="py-2 pr-4 text-right financial-data">{w.reached}</td>
                <td className="py-2 pr-4 text-right financial-data">{w.never_reached}</td>
                <td className="py-2 pr-4 text-right financial-data">{formatHours(w.median_hours)}</td>
                <td className="py-2 text-right financial-data">{formatHours(w.p90_hours)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Health({ data }) {
  const jobs = Object.entries(data.scheduler?.jobs ?? {});
  const backlog = data.backlog;
  return (
    <>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span>Database</span><StatusBadge status={data.database?.status ?? "unknown"} />
        <span>Scheduler</span><StatusBadge status={data.scheduler?.status ?? "unknown"} />
        {data.turnstile && (<><span>Bot check</span><StatusBadge status={data.turnstile.status} /></>)}
      </div>
      <h3 className="eyebrow mb-2 mt-6">Jobs</h3>
      <ul className="text-sm">
        {jobs.map(([name, job]) => (
          <li key={name} className="flex items-center justify-between gap-3 border-t border-hairline py-2">
            <span>{name}</span>
            <span className="flex items-center gap-3">
              <span className="text-muted">{formatDate(job.last_success_at)}</span>
              <StatusBadge status={job.status} />
            </span>
          </li>
        ))}
      </ul>
      <h3 className="eyebrow mb-2 mt-6">Providers (this instance)</h3>
      <ul className="text-sm">
        {Object.entries(data.providers ?? {}).map(([name, provider]) => (
          <li key={name} className="flex items-center justify-between gap-3 border-t border-hairline py-2">
            <span className="capitalize">{name}</span>
            <StatusBadge status={provider.status} />
          </li>
        ))}
      </ul>
      {backlog && (
        <>
          <h3 className="eyebrow mb-2 mt-6">Backlog</h3>
          <dl className="grid grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-4">
            <Stat label="Stripe events failed" value={backlog.stripe_events.failed} />
            <Stat label="Stripe events quarantined" value={backlog.stripe_events.quarantined} />
            <Stat label="Stripe events received" value={backlog.stripe_events.received} />
            <Stat label="Erasures awaiting Stripe" value={backlog.erasure_records_pending_stripe} />
            <Stat label="Outbox pending" value={backlog.notification_outbox.pending} />
            <Stat label="Outbox failed" value={backlog.notification_outbox.failed} />
            <Stat label="Open broker syncs" value={backlog.broker_sync_runs_open} />
            <Stat label="Brokers needing attention" value={backlog.broker_connections_needing_attention} />
          </dl>
        </>
      )}
    </>
  );
}

function UsersTable() {
  const [page, setPage] = useState(1);
  const query = useQuery({ queryKey: ["admin", "users", page], queryFn: () => fetchAdminUsers(page, PAGE_SIZE), ...queryOptions });
  return (
    <Panel icon={Users} title="Users" query={query}>
      {(data) => {
        const pages = Math.max(1, Math.ceil(data.total / data.page_size));
        return (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="eyebrow text-left">
                    <th className="py-2 pr-4">E-mail</th>
                    <th className="py-2 pr-4">Created</th>
                    <th className="py-2 pr-4">Plan</th>
                    <th className="py-2 pr-4">Last seen</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((user) => (
                    <tr key={user.id} className="border-t border-hairline">
                      <td className="py-2 pr-4" title={user.id}>{user.email_masked}</td>
                      <td className="py-2 pr-4">{formatDate(user.created_at)}</td>
                      <td className="py-2 pr-4">{user.plan ? `${user.plan} (${user.plan_source})` : "—"}</td>
                      <td className="py-2 pr-4">{formatDate(user.last_seen_at)}</td>
                      <td className="py-2">
                        {user.disabled ? <Badge tone="loss">disabled</Badge> : user.email_verified ? <Badge tone="gain">verified</Badge> : <Badge tone="warn">unverified</Badge>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <nav aria-label="Users pages" className="mt-3 flex items-center justify-between gap-3 text-xs text-muted">
              <span className="tabular-nums">Page {data.page} of {pages} ({data.total} users)</span>
              <span className="flex gap-2">
                <button type="button" className="btn-ghost text-xs px-2 py-1" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
                <button type="button" className="btn-ghost text-xs px-2 py-1" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
              </span>
            </nav>
          </>
        );
      }}
    </Panel>
  );
}

export default function Admin() {
  const { user } = useAuth();
  const allowed = !!user?.is_admin;
  const overview = useQuery({ queryKey: ["admin", "overview"], queryFn: fetchAdminOverview, enabled: allowed, ...queryOptions });
  const firstValue = useQuery({ queryKey: ["admin", "first-value"], queryFn: fetchAdminFirstValue, enabled: allowed, ...queryOptions });
  const health = useQuery({ queryKey: ["admin", "health"], queryFn: fetchAdminHealth, enabled: allowed, ...queryOptions });

  if (!allowed || [overview, firstValue, health].some((q) => isNotFound(q.error))) {
    return <NotFound signedIn />;
  }

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <header>
        <h1 className="font-display text-2xl font-bold tracking-tight">Admin</h1>
        <p className="mt-1 text-sm text-muted">
          Read-only operator view. Every page view is written to the audit log. E-mail addresses are masked; no portfolio data is shown.
        </p>
      </header>
      <Panel icon={ShieldCheck} title="Overview" query={overview}>{(data) => <Overview data={data} />}</Panel>
      <Panel icon={Timer} title="Time to first value" query={firstValue}>{(data) => <FirstValue data={data} />}</Panel>
      <Panel icon={Activity} title="Health and queues" query={health}>{(data) => <Health data={data} />}</Panel>
      <UsersTable />
    </div>
  );
}
