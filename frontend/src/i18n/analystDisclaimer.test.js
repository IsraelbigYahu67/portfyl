import { describe, expect, it } from "vitest";

import cs from "./messages/cs";
import de from "./messages/de";
import es from "./messages/es";
import fr from "./messages/fr";
import it_ from "./messages/it";
import nl from "./messages/nl";
import pl from "./messages/pl";
import pt from "./messages/pt";

const WITHOUT_DATE = "Source: {source}, third-party analyst opinions, neither investment advice nor a Portfyl recommendation.";
const WITH_DATE = `${WITHOUT_DATE} Data fetched {date}.`;

// The regulatory term for "investment advice" in each language: the analyst note
// must say it is NOT that, not only that it is not a Portfyl recommendation.
const ADVICE_TERM = {
  cs: [cs, /investiční doporučení/],
  de: [de, /Anlageberatung/],
  es: [es, /asesoramiento de inversión/],
  fr: [fr, /conseil en investissement/],
  it: [it_, /consulenza in materia di investimenti/],
  nl: [nl, /beleggingsadvies/],
  pl: [pl, /poradą inwestycyjną/],
  pt: [pt, /aconselhamento de investimento/],
};

describe("analyst source note: not investment advice", () => {
  for (const [language, [catalog, term]] of Object.entries(ADVICE_TERM)) {
    it(`${language} says it is not investment advice, with and without the date`, () => {
      expect(catalog[WITHOUT_DATE]).toMatch(term);
      expect(catalog[WITHOUT_DATE]).toContain("{source}");
      expect(catalog[WITH_DATE]).toMatch(term);
      expect(catalog[WITH_DATE]).toContain("{source}");
      expect(catalog[WITH_DATE]).toContain("{date}");
    });
  }

  it("keeps the exact Czech wording the owner chose", () => {
    expect(cs[WITHOUT_DATE]).toBe("Zdroj: {source}, názory analytiků třetích stran, nejde o investiční doporučení ani o doporučení Portfylu.");
  });
});
