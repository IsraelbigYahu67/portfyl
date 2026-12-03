import { render, screen } from '@testing-library/react';
import { afterEach, beforeEach } from 'vitest';
import { reportError } from '../../errorMonitoring';
import RouteBoundary from './RouteBoundary';

vi.mock('../../errorMonitoring', () => ({ reportError: vi.fn() }));

const suppressExpected = event => event.preventDefault();
const realLocation = window.location;
let reload;

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => {});
  window.addEventListener('error', suppressExpected);
  window.sessionStorage.clear();
  reportError.mockClear();
  reload = vi.fn();
  Object.defineProperty(window, 'location', { configurable: true, value: { ...realLocation, reload } });
});
afterEach(() => {
  window.removeEventListener('error', suppressExpected);
  Object.defineProperty(window, 'location', { configurable: true, value: realLocation });
  vi.restoreAllMocks();
});

const thrower = message => function Broken() { throw new TypeError(message); };

it('shows the crash screen and reports an ordinary render error', () => {
  const Broken = thrower('chunk unavailable');
  render(<RouteBoundary><Broken /></RouteBoundary>);
  expect(screen.getByRole('alert')).toHaveTextContent('This page could not load');
  expect(screen.getByRole('button', { name: 'Reload page' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Go to home page' })).toHaveAttribute('href', '/');
  expect(reload).not.toHaveBeenCalled();
  expect(reportError).toHaveBeenCalledWith(expect.any(Error), expect.objectContaining({
    extra: expect.objectContaining({ componentStack: expect.any(String) }),
  }));
});

it('renders the full-screen layout when asked and inline by default', () => {
  const Broken = thrower('boom');
  const { container, unmount } = render(<RouteBoundary><Broken /></RouteBoundary>);
  expect(container.querySelector('main')).toBeNull();
  unmount();
  const full = render(<RouteBoundary fullScreen><Broken /></RouteBoundary>);
  expect(full.container.querySelector('main')).not.toBeNull();
});

it('reloads once, quietly, when a lazy chunk is gone after a deploy', () => {
  const Broken = thrower('Failed to fetch dynamically imported module: /assets/Dashboard-x.js');
  render(<RouteBoundary><Broken /></RouteBoundary>);
  expect(reload).toHaveBeenCalledTimes(1);
  expect(screen.getByRole('status')).toHaveTextContent('Updating Portfyl');
  expect(screen.queryByText('This page could not load')).toBeNull();
  expect(reportError).not.toHaveBeenCalled();
});

it('shows "Portfyl has been updated" when the reload already happened', () => {
  window.sessionStorage.setItem('portfyl_stale_build_reload_at', String(Date.now()));
  const Broken = thrower('Importing a module script failed.');
  render(<RouteBoundary><Broken /></RouteBoundary>);
  expect(reload).not.toHaveBeenCalled();
  expect(screen.getByRole('alert')).toHaveTextContent('Portfyl has been updated');
  expect(screen.getByRole('button', { name: 'Reload page' })).toBeInTheDocument();
  expect(reportError).toHaveBeenCalledWith(expect.any(Error), expect.objectContaining({ level: 'warning' }));
});
