vi.mock('@sentry/react', () => ({ init: vi.fn(), captureException: vi.fn() }));

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
  vi.clearAllMocks();
});

it('does not load the Sentry SDK without VITE_SENTRY_DSN', async () => {
  vi.stubEnv('VITE_SENTRY_DSN', '');
  const { initErrorMonitoring } = await import('./errorMonitoring?no-dsn-init');
  expect(initErrorMonitoring()).toBeNull();
  const Sentry = await import('@sentry/react');
  expect(Sentry.init).not.toHaveBeenCalled();
});

it('lazily loads and initializes Sentry once VITE_SENTRY_DSN is set', async () => {
  vi.stubEnv('VITE_SENTRY_DSN', 'https://example.invalid/1');
  const { initErrorMonitoring } = await import('./errorMonitoring?with-dsn-init');
  await initErrorMonitoring();
  const Sentry = await import('@sentry/react');
  expect(Sentry.init).toHaveBeenCalledWith(expect.objectContaining({
    dsn: 'https://example.invalid/1',
    sendDefaultPii: false,
  }));
});

it('reportError is a no-op without a configured DSN', async () => {
  vi.stubEnv('VITE_SENTRY_DSN', '');
  const { reportError } = await import('./errorMonitoring?no-dsn-report');
  expect(reportError(new Error('boom'))).toBeNull();
  const Sentry = await import('@sentry/react');
  expect(Sentry.captureException).not.toHaveBeenCalled();
});

it('reportError forwards to Sentry.captureException once the SDK is loaded', async () => {
  vi.stubEnv('VITE_SENTRY_DSN', 'https://example.invalid/1');
  const { reportError } = await import('./errorMonitoring?with-dsn-report');
  const error = new Error('boom');
  await reportError(error, { extra: { x: 1 } });
  const Sentry = await import('@sentry/react');
  expect(Sentry.captureException).toHaveBeenCalledWith(error, { extra: { x: 1 } });
});

const PID = '7d3f2b1e-9c4a-4e55-8a0f-0b1c2d3e4f5a';

it('passes scrubbing hooks to Sentry.init', async () => {
  vi.stubEnv('VITE_SENTRY_DSN', 'https://example.invalid/1');
  const { initErrorMonitoring } = await import('./errorMonitoring?with-hooks');
  await initErrorMonitoring();
  const Sentry = await import('@sentry/react');
  expect(Sentry.init).toHaveBeenCalledWith(expect.objectContaining({
    beforeSend: expect.any(Function),
    beforeBreadcrumb: expect.any(Function),
  }));
});

it('beforeSend filters portfolio_id in request url, query string and breadcrumbs', async () => {
  const { scrubEvent } = await import('./errorMonitoring?scrub-event');
  const event = scrubEvent({
    request: {
      url: `https://portfyl.com/api/portfolio/summary?portfolio_id=${PID}&x=1`,
      query_string: `portfolio_id=${PID}&x=1`,
    },
    breadcrumbs: [
      { type: 'http', data: { url: `/api/dividends?x=1&portfolio_id=${PID}`, method: 'GET' } },
      { type: 'navigation', data: { from: `/a?portfolio_id=${PID}`, to: '/b?y=2' } },
    ],
  });
  expect(event.request.url).toBe('https://portfyl.com/api/portfolio/summary?portfolio_id=[Filtered]&x=1');
  expect(event.request.query_string).toBe('portfolio_id=[Filtered]&x=1');
  expect(event.breadcrumbs[0].data.url).toBe('/api/dividends?x=1&portfolio_id=[Filtered]');
  expect(event.breadcrumbs[1].data.from).toBe('/a?portfolio_id=[Filtered]');
  expect(event.breadcrumbs[1].data.to).toBe('/b?y=2');
});

it('beforeSend leaves events without the parameter unchanged', async () => {
  const { scrubEvent } = await import('./errorMonitoring?scrub-unchanged');
  const event = { request: { url: 'https://portfyl.com/pricing?a=1', query_string: 'a=1' } };
  expect(scrubEvent(structuredClone(event))).toEqual(event);
  expect(scrubEvent({})).toEqual({});
});

it('beforeBreadcrumb filters http and navigation breadcrumbs', async () => {
  const { scrubBreadcrumb } = await import('./errorMonitoring?scrub-crumb');
  const http = scrubBreadcrumb({ category: 'fetch', data: { url: `/api/x?portfolio_id=${PID}` } });
  expect(http.data.url).toBe('/api/x?portfolio_id=[Filtered]');
  const nav = scrubBreadcrumb({ category: 'navigation', data: { from: '/a', to: `/b?portfolio_id=${PID}&z=1` } });
  expect(nav.data.to).toBe('/b?portfolio_id=[Filtered]&z=1');
  expect(scrubBreadcrumb({ message: 'click' })).toEqual({ message: 'click' });
});

it('filters portfolio_id in a free-text breadcrumb message and keeps its tail', async () => {
  const { scrubBreadcrumb } = await import('./errorMonitoring?scrub-free-text');
  const crumb = scrubBreadcrumb({
    message: `GET /api/analytics/x?portfolio_id=${PID} HTTP/1.1 200`,
  });
  expect(crumb.message).toBe('GET /api/analytics/x?portfolio_id=[Filtered] HTTP/1.1 200');
});
