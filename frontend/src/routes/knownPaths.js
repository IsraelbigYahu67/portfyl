import { matchPath } from "react-router-dom";
import { appPathsFor } from "./appPaths";

const EDITION = import.meta.env.VITE_PORTFYL_EDITION;

// True when `pathname` is an address this build of the app really serves
// (routes/appPaths.js). Anything else is a wrong link and gets the 404 screen.
// `edition` is only passed by tests.
export const isKnownAppPath = (pathname, edition = EDITION) =>
  appPathsFor(edition).some((pattern) => matchPath({ path: pattern, end: true }, pathname) !== null);
