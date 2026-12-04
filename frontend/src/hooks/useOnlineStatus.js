import { useSyncExternalStore } from "react";

function subscribe(onChange) {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

// `navigator.onLine` is false only when the browser knows there is no network;
// true can still mean "no route to the internet", so treat it as a hint.
const getSnapshot = () => navigator.onLine !== false;

// Prerender / SSR has no window to watch: assume online. (subscribe and
// getSnapshot are never called on the server.)
const getServerSnapshot = () => true;

export function useOnlineStatus() {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
