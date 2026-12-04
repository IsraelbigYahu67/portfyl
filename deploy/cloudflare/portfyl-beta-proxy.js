// Worker entry. The proxy logic is in proxy.js so it can be tested offline;
// the outage page is imported from its single source file, which wrangler
// bundles as text (default `.html` module rule). Do not copy the page here.
import OUTAGE_HTML from "../../frontend/public/errors/outage.html";
import { createProxy } from "./proxy.js";

export default {
  fetch: createProxy({ outageHtml: OUTAGE_HTML }),
};
