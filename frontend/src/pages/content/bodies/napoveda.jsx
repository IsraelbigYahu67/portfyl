import { CONTENT_PAGES } from "../../../seo/pages";
import { pagesUnderPrefix } from "../../../lib/calculators/registryList";

// MAINTENANCE RULE (internal, not reader text): a change that alters a
// procedure described in the app updates the matching help article (its text
// and its `lastmod`) in the same PR.
//
// The list is built from the content-page registry by path prefix
// (/napoveda/), so a new help article shows up here by being registered and
// nowhere else. Never write the entries by hand.
export default function Napoveda() {
  const articles = pagesUnderPrefix(CONTENT_PAGES, { prefix: "/napoveda/" });
  return (
    <>
      <p>
        Tady najdete návody k Portfylu: jak do něj dostat obchody z brokera, jak počítá výnos, dividendy a měny a co dělat, když se něco nepovede.
        Každý návod vychází z toho, jak aplikace funguje dnes.
      </p>
      <ul>
        {articles.map((page) => (
          <li key={page.path}>
            <a href={page.path}>{page.heading ?? page.title}</a>
            <p>{page.description}</p>
          </li>
        ))}
      </ul>
      <p>
        Nenašli jste odpověď? Napište na <a href="mailto:support@portfyl.com">support@portfyl.com</a>.
      </p>
    </>
  );
}
