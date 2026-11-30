import { useMemo, useState } from "react";
import { portfolioIncome, INCOME_LIMITS } from "../../../lib/calculators/portfolioIncome";
import { parseDecimal, parseInteger } from "../../../lib/calculators/parse";
import { czk, czechYears, fieldText, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, Legend, NumberField, useMounted } from "../calculators/ui";
import { SERIES_COLORS, TwoLinesChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// The worked example in the prerendered HTML: 40 000 Kč of monthly spending in
// today's crowns, a withdrawal rate of 4 %, inflation 2,5 %, a return of 5 %
// and a horizon of 30 years. Every number is an illustration of a model, not a
// forecast and not a recommendation.
const DEFAULTS = { monthly: "40000", rate: fieldText(4), inflation: fieldText(2.5), ret: fieldText(5), years: "30" };

const ERRORS = {
  spending: "Měsíční výdaje musí být číslo větší než 0 a nejvýše 100 000 000 Kč, například 40000.",
  rate: "Míra výběru musí být číslo od 0,1 do 20 %, například 4 nebo 3,5.",
  inflation: "Inflace musí být číslo od −10 do 50 %, například 2,5.",
  return: "Očekávaný výnos musí být číslo od −50 do 50 %, například 5 nebo 5,5.",
  years: `Horizont musí být celé číslo od 1 do ${INCOME_LIMITS.maxYears} let.`,
};

const INVALID_FIELDS = { spending: ["monthly"], rate: ["rate"], inflation: ["inflation"], return: ["ret"], years: ["years"] };

export default function KalkulackaRenta() {
  const mounted = useMounted();
  const track = useCalculatorUsed("portfolio-income", "cs");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    monthlySpending: parseDecimal(values.monthly),
    withdrawalRatePct: parseDecimal(values.rate),
    inflationPct: parseDecimal(values.inflation),
    returnPct: parseDecimal(values.ret),
    years: parseInteger(values.years),
  }), [values]);
  const result = useMemo(() => portfolioIncome(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const field = (name, label, extra = {}) => (
    <NumberField label={label} value={values[name]} onChange={change(name)} readOnly={!mounted} invalid={invalid.includes(name)} {...extra} />
  );

  const outcome = result.ok
    ? (result.depletedInYear
      ? `Za těchto předpokladů by se portfolio vyčerpalo v ${result.depletedInYear}. roce a výběr v tomto roce by už nepokryl celé výdaje. `
      + `Do té doby by se z něj vybralo celkem ${czk(result.totalWithdrawn)}.`
      : `Za těchto předpokladů portfolio vydrží celý horizont ${czechYears(input.years)}. Na jeho konci v něm zůstane ${czk(result.endBalance)}, `
      + `v dnešních cenách asi ${czk(result.endBalanceToday)}.`)
    : "";

  return (
    <>
      <p>
        Kolik peněz potřebuji, abych mohl žít z portfolia? Odpověď závisí na tom, kolik utrácíte a kolik procent z portfolia ročně vybíráte.
        Zadejte měsíční výdaje v dnešních korunách, míru výběru, inflaci, výnos a horizont. Kalkulačka spočítá potřebný kapitál a ukáže model,
        jak by se hodnota portfolia vyvíjela, když z něj vybíráte částku rostoucí s inflací. Nic se neposílá na server a nemusíte se registrovat.
      </p>
      <p>
        <strong>Toto je model s předpoklady, ne investiční rada ani doporučení.</strong> Míru výběru, výnos i inflaci volíte vy a kalkulačka žádnou
        hodnotu nedoporučuje. Skutečný vývoj trhů se od pevných předpokladů vždy liší.
      </p>

      <h2>Spočítejte si potřebný kapitál</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka potřebného kapitálu pro život z portfolia">
        {field("monthly", "Měsíční výdaje v dnešních cenách (Kč)", { hint: "Částka, kterou chcete z portfolia každý měsíc utratit, vyjádřená v dnešních korunách." })}
        {field("rate", "Míra výběru za rok (%)", { hint: "Kolik procent počátečního kapitálu vyberete v prvním roce. Je to volba pro výpočet, ne doporučení.", maxLength: 6 })}
        {field("inflation", "Inflace za rok (%)", { hint: "O kolik procent ročně rostou vaše výdaje a tím i roční výběr.", maxLength: 6 })}
        {field("ret", "Očekávaný výnos portfolia za rok (%)", { hint: "Předpoklad pro výpočet, ne předpověď.", maxLength: 6 })}
        {field("years", "Horizont (počet let)", { inputMode: "numeric", maxLength: 2 })}
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={czk(result.requiredCapital)}
            text={
              `Při měsíčních výdajích ${czk(input.monthlySpending)} v dnešních korunách (to je ${czk(result.yearlySpending)} ročně) a míře výběru ${percent(input.withdrawalRatePct, 1)} `
              + `vychází potřebný kapitál na ${czk(result.requiredCapital)}. Model počítá s výnosem ${percent(input.returnPct, 1)} ročně a s inflací ${percent(input.inflationPct, 1)} ročně, `
              + `o kterou výběry každým rokem rostou. ${outcome} Je to model s předpoklady, ne předpověď ani doporučení.`
            }
          />

          <table className="calc-table">
            <caption>Potřebný kapitál při různé míře výběru (stejné měsíční výdaje)</caption>
            <thead>
              <tr><th scope="col">Míra výběru za rok</th><th scope="col">Potřebný kapitál</th></tr>
            </thead>
            <tbody>
              {result.capitalByRate.map((entry) => (
                <tr key={entry.ratePct}>
                  <th scope="row">{percent(entry.ratePct, 1)}</th>
                  <td>{czk(entry.capital)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <TwoLinesChart
            points={result.points}
            keys={["balance"]}
            title={`Modelová hodnota portfolia po letech, od roku 0 do roku ${input.years}`}
            caption={
              result.depletedInYear
                ? `Čára od počátečního kapitálu ${czk(result.requiredCapital)} klesá a v ${result.depletedInYear}. roce dosáhne nuly. Přesná čísla jsou v tabulce.`
                : `Čára od počátečního kapitálu ${czk(result.requiredCapital)} do ${input.years}. roku, kdy je v portfoliu ${czk(result.endBalance)}. Přesná čísla jsou v tabulce.`
            }
          />
          <Legend items={[{ label: "Hodnota portfolia po výběrech", color: SERIES_COLORS[0] }]} />

          <table className="calc-table">
            <caption>Vývoj po letech (výběr na začátku roku, hodnota na konci roku)</caption>
            <thead>
              <tr><th scope="col">Rok</th><th scope="col">Výběr v roce</th><th scope="col">Hodnota portfolia</th></tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.year}>
                  <th scope="row">{row.year}</th>
                  <td>{czk(row.withdrawal)}</td>
                  <td>{czk(row.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcError>{ERRORS[result.error]}</CalcError>
      )}

      <h2>Jak se výpočet dělá</h2>
      <p>
        Potřebný kapitál je roční výdaj dělený mírou výběru: <code>kapitál = 12 × měsíční výdaje ÷ míra výběru</code>. Při 40 000 Kč měsíčně a míře
        výběru 4 % je to 480 000 Kč ročně ÷ 0,04, tedy 12 000 000 Kč. Čím nižší míru výběru zvolíte, tím větší kapitál potřebujete.
      </p>
      <p>
        Potom model projde rok po roce. Na začátku roku vybere roční výdaj, který se každý rok zvýší o inflaci:{" "}
        <code>výběr v roce t = 12 × měsíční výdaje × (1 + inflace)<sup>t − 1</sup></code>. Zbytek portfolia vyroste o zadaný roční výnos:{" "}
        <code>hodnota na konci roku = (hodnota na začátku roku − výběr) × (1 + výnos)</code>. Když na začátku roku zbývá méně, než kolik výdaje
        vyžadují, portfolio se v tom roce vyčerpá a model v tabulce skončí. U hodnoty na konci horizontu se uvádí i částka v dnešních cenách,
        tedy očištěná o inflaci.
      </p>

      <h2>Co kalkulačka nezohledňuje</h2>
      <ul>
        <li>
          <strong>Pevný výnos.</strong> Výnos je tu každý rok stejný. Skutečné výnosy kolísají a záleží i na tom, v jakém pořadí přicházejí: špatné roky
          hned na začátku čerpání zasáhnou portfolio víc než stejné roky na konci.
        </li>
        <li>
          <strong>Poplatky a další náklady.</strong> Kalkulačka počítá s výnosem, který zadáte, a nic dalšího z něj neodečítá.
        </li>
        <li>
          <strong>Skutečný život.</strong> Výdaje se v životě mění, mohou přibýt jiné příjmy, třeba důchod, nebo nečekané výdaje. Model s tím nepočítá.
          Slouží k odhadnutí řádu čísel, ne k plánování konkrétních rozhodnutí.
        </li>
      </ul>

      <h2>Co dál</h2>
      <p>
        Jak rychle se kapitál nasbírá, si spočítáte v <a href="/kalkulacky/slozene-uroceni/">kalkulačce složeného úročení</a>, jak moc ho umenšují
        poplatky, v <a href="/kalkulacky/dopad-poplatku/">kalkulačce dopadu poplatků</a>. Portfyl počítá výkonnost a dividendy z vašich skutečných
        obchodů: <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak počítáme" here instead of the landing. */}
    </>
  );
}
