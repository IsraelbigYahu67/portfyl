import { useMemo, useState } from "react";
import { dividendReinvestment, DIVIDEND_LIMITS } from "../../../lib/calculators/dividendReinvestment";
import { parseDecimal, parseInteger } from "../../../lib/calculators/parse";
import { czk, czechYears, fieldText, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, Legend, NumberField, SelectField, useMounted } from "../calculators/ui";
import { SERIES_COLORS, TwoLinesChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// The worked example in the prerendered HTML: 100 000 Kč, a dividend yield of
// 3 % in the first year, dividends growing 5 % a year, the price growing 4 % a
// year, 20 years, dividends reinvested. An illustration of a model, not a
// forecast and not any real security.
const DEFAULTS = { initial: "100000", yieldPct: fieldText(3), dividendGrowth: fieldText(5), priceGrowth: fieldText(4), years: "20", reinvest: "yes" };

const REINVEST_OPTIONS = [["yes", "Reinvestovat (koupit za ně další podíly)"], ["no", "Nereinvestovat (nechat si je vyplatit)"]];

const ERRORS = {
  initial: "Počáteční hodnota musí být číslo větší než 0 a nejvýše 1 000 000 000 Kč, například 100000.",
  yield: "Dividendový výnos musí být číslo od 0 do 50 %, například 3 nebo 3,5.",
  dividend_growth: "Růst dividendy musí být číslo od −50 do 50 %, například 5 nebo −2.",
  price_growth: "Růst ceny musí být číslo od −50 do 50 %, například 4 nebo −2,5.",
  years: `Počet let musí být celé číslo od 1 do ${DIVIDEND_LIMITS.maxYears}.`,
  reinvest: "Vyberte, zda dividendy reinvestujete.",
};

const INVALID_FIELDS = { initial: ["initial"], yield: ["yieldPct"], dividend_growth: ["dividendGrowth"], price_growth: ["priceGrowth"], years: ["years"] };

export default function KalkulackaReinvesticeDividend() {
  const mounted = useMounted();
  const track = useCalculatorUsed("dividend-reinvestment", "cs");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    initial: parseDecimal(values.initial),
    yieldPct: parseDecimal(values.yieldPct),
    dividendGrowthPct: parseDecimal(values.dividendGrowth),
    priceGrowthPct: parseDecimal(values.priceGrowth),
    years: parseInteger(values.years),
    reinvest: values.reinvest === "yes" ? true : values.reinvest === "no" ? false : null,
  }), [values]);
  const result = useMemo(() => dividendReinvestment(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const field = (name, label, extra = {}) => (
    <NumberField label={label} value={values[name]} onChange={change(name)} readOnly={!mounted} invalid={invalid.includes(name)} {...extra} />
  );

  let sentence = "";
  if (result.ok) {
    const { reinvested, plain, extraFromReinvesting } = result;
    const reinvestedText = `S reinvestovanými dividendami naroste portfolio za ${czechYears(input.years)} na ${czk(reinvested.value)} a dividendy, které se do něj vrátily, dají dohromady ${czk(reinvested.dividends)}.`;
    const plainText = `Bez reinvestice bude hodnota portfolia ${czk(plain.value)}, vyplacené dividendy ${czk(plain.dividends)} a dohromady ${czk(plain.total)}.`;
    const difference = extraFromReinvesting >= 0
      ? `Reinvestice tak v tomto modelu přidá ${czk(extraFromReinvesting)}.`
      : `Reinvestice tak v tomto modelu ubere ${czk(-extraFromReinvesting)}, protože se za dividendy kupují podíly, které v modelu ztrácejí hodnotu.`;
    sentence = (
      `Při počáteční hodnotě ${czk(input.initial)}, dividendovém výnosu ${percent(input.yieldPct, 1)} v prvním roce, růstu dividendy ${percent(input.dividendGrowthPct, 1)} `
      + `a růstu ceny ${percent(input.priceGrowthPct, 1)} ročně vychází takto. ${input.reinvest ? `${reinvestedText} ${plainText}` : `${plainText} ${reinvestedText}`} ${difference}`
    );
  }

  return (
    <>
      <p>
        Reinvestice dividend znamená, že za vyplacenou dividendu koupíte další podíly, které příště vyplatí dividendu také. Zadejte počáteční hodnotu,
        dividendový výnos, růst dividendy a růst ceny a kalkulačka porovná dvě cesty: dividendy reinvestované a dividendy vyplácené. Nic se neposílá
        na server a nemusíte se registrovat.
      </p>
      <p>
        <strong>Toto je model s předpoklady, ne investiční rada ani doporučení.</strong> Zadané hodnoty jsou ilustrace, ne předpověď výnosu ani dividend
        žádné konkrétní akcie nebo fondu.
      </p>

      <h2>Spočítejte si dopad reinvestice</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka reinvestice dividend">
        {field("initial", "Počáteční hodnota (Kč)")}
        {field("yieldPct", "Dividendový výnos v prvním roce (%)", { hint: "Dividenda za první rok v procentech z počáteční hodnoty.", maxLength: 6 })}
        {field("dividendGrowth", "Růst dividendy za rok (%)", { hint: "O kolik procent ročně se dividenda na jeden podíl zvyšuje. Záporné číslo je pokles.", maxLength: 6 })}
        {field("priceGrowth", "Růst ceny za rok (%)", { hint: "Předpoklad pro výpočet, ne předpověď.", maxLength: 6 })}
        {field("years", "Počet let", { inputMode: "numeric", maxLength: 2 })}
        <SelectField label="Dividendy" value={values.reinvest} onChange={change("reinvest")} options={REINVEST_OPTIONS} disabled={!mounted} />
      </form>

      {result.ok ? (
        <>
          <CalcResult figure={czk(result.chosen.total)} text={sentence} />

          <TwoLinesChart
            points={result.points}
            keys={["plainTotal", "reinvestedValue"]}
            title={`Hodnota po letech: bez reinvestice a s reinvesticí dividend, od roku 0 do roku ${input.years}`}
            caption={`Dvě čáry od začátku do ${input.years}. roku. Na konci je rozdíl mezi nimi ${czk(Math.abs(result.extraFromReinvesting))}. Přesná čísla jsou v tabulce.`}
          />
          <Legend items={[
            { label: "Bez reinvestice (hodnota portfolia a vyplacené dividendy)", color: SERIES_COLORS[0] },
            { label: "S reinvesticí", color: SERIES_COLORS[1] },
          ]} />

          <table className="calc-table">
            <caption>Vývoj po letech (hodnoty na konci roku)</caption>
            <thead>
              <tr>
                <th scope="col">Rok</th>
                <th scope="col">S reinvesticí: hodnota</th>
                <th scope="col">S reinvesticí: dividendy celkem</th>
                <th scope="col">Bez reinvestice: hodnota</th>
                <th scope="col">Bez reinvestice: dividendy celkem</th>
              </tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.year}>
                  <th scope="row">{row.year}</th>
                  <td>{czk(row.reinvestedValue)}</td>
                  <td>{czk(row.reinvestedDividends)}</td>
                  <td>{czk(row.plainValue)}</td>
                  <td>{czk(row.plainDividends)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcError>{ERRORS[result.error]}</CalcError>
      )}

      <h2>Jak se reinvestice počítá</h2>
      <p>
        Cena jednoho podílu na začátku je 1 a každý rok naroste o zadaný růst ceny. Dividenda na jeden podíl je v prvním roce rovna dividendovému výnosu
        a každý další rok naroste o růst dividendy: <code>dividenda v roce t = výnos × (1 + růst dividendy)<sup>t − 1</sup></code>. Vyplácí se na konci roku
        z podílů, které jste během roku drželi.
      </p>
      <p>
        Když dividendy reinvestujete, koupíte za ně na konci roku nové podíly za tehdejší cenu: <code>podíly po roce = podíly před rokem × (1 + dividenda ÷ cena)</code>.
        Hodnota portfolia je počet podílů krát cena. Když dividendy nereinvestujete, počet podílů zůstává stejný a vyplacená dividenda zůstane v hotovosti
        bez úroku. Proto je u cesty bez reinvestice součet hodnoty portfolia a vyplacených dividend to, s čím se reinvestice srovnává.
      </p>

      <h2>Co kalkulačka nezohledňuje</h2>
      <ul>
        <li>
          <strong>Pevné předpoklady.</strong> Dividendy i cena rostou každý rok stejně. Skutečné dividendy se mohou snížit nebo zrušit a cena kolísá,
          takže zadaná hodnota není předpověď.
        </li>
        <li>
          <strong>Poplatky a další náklady.</strong> Kalkulačka s nimi nepočítá, každá reinvestice je tu zdarma a lze koupit i zlomek podílu.
        </li>
        <li>
          <strong>Hotovost bez úroku.</strong> U cesty bez reinvestice se vyplacené dividendy nijak neinvestují. Kdybyste je použili jinak, výsledek se změní.
        </li>
      </ul>

      <h2>Co dál</h2>
      <p>
        Obecný růst vkladů si spočítáte v <a href="/kalkulacky/slozene-uroceni/">kalkulačce složeného úročení</a>. Dopad poplatků na dlouhodobý výsledek ukáže{" "}
        <a href="/kalkulacky/dopad-poplatku/">kalkulačka dopadu poplatků</a>. Portfyl počítá z vašich skutečných obchodů i přijaté dividendy:{" "}
        <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak počítáme" here instead of the landing. */}
    </>
  );
}
