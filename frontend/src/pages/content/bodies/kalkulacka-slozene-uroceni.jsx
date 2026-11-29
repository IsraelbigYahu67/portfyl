import { useMemo, useState } from "react";
import { compoundInterest, LIMITS } from "../../../lib/calculators/compoundInterest";
import { parseDecimal, parseInteger } from "../../../lib/calculators/parse";
import { czk, czechYears, fieldText, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, Legend, NumberField, SelectField, useMounted } from "../calculators/ui";
import { SERIES_COLORS, StackedBarsChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// Defaults make the prerendered worked example: 100 000 Kč at the start,
// 5 000 Kč a month, 20 years, 6 % a year. They are an illustration, not a forecast.
const DEFAULTS = { initial: "100000", deposit: "5000", frequency: "monthly", years: "20", rate: fieldText(6) };

const FREQUENCY_OPTIONS = [["monthly", "Měsíčně"], ["quarterly", "Čtvrtletně"], ["yearly", "Ročně"]];
const FREQUENCY_WORDS = { monthly: "měsíčně", quarterly: "čtvrtletně", yearly: "ročně" };

const ERRORS = {
  initial: "Počáteční vklad musí být číslo od 0 do 1 000 000 000 Kč, například 100000.",
  deposit: "Pravidelný vklad musí být číslo od 0 do 1 000 000 000 Kč, například 5000.",
  years: `Počet let musí být celé číslo od 1 do ${LIMITS.maxYears}.`,
  return: "Roční výnos musí být číslo od −50 do 50 %, například 6 nebo 6,5.",
  frequency: "Vyberte, jak často vkládáte.",
  nothing_invested: "Zadejte počáteční vklad nebo pravidelný vklad větší než nula.",
};

const INVALID_FIELDS = {
  initial: ["initial"], deposit: ["deposit"], years: ["years"], return: ["rate"], nothing_invested: ["initial", "deposit"],
};

export default function KalkulackaSlozeneUroceni() {
  const mounted = useMounted();
  const track = useCalculatorUsed("compound-interest", "cs");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    initial: parseDecimal(values.initial),
    deposit: parseDecimal(values.deposit),
    frequency: values.frequency,
    years: parseInteger(values.years),
    annualReturnPct: parseDecimal(values.rate),
  }), [values]);
  const result = useMemo(() => compoundInterest(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const hasLoss = result.ok && result.rows.some((row) => row.balance < row.deposited);

  return (
    <>
      <p>
        Složené úročení znamená, že se výnos připisuje i k dříve vydělanému výnosu, takže peníze rostou čím dál rychleji.
        Zadejte počáteční částku, pravidelný vklad, počet let a výnos, který si pro výpočet zvolíte, a kalkulačka ukáže,
        kolik jste vložili a kolik z výsledné částky tvoří výnos. Nic se neposílá na server a nemusíte se registrovat.
      </p>

      <h2>Spočítejte si růst vkladů</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka složeného úročení">
        <NumberField label="Počáteční vklad (Kč)" value={values.initial} onChange={change("initial")} readOnly={!mounted} invalid={invalid.includes("initial")} />
        <NumberField label="Pravidelný vklad (Kč)" value={values.deposit} onChange={change("deposit")} readOnly={!mounted} invalid={invalid.includes("deposit")} />
        <SelectField label="Jak často vkládáte" value={values.frequency} onChange={change("frequency")} options={FREQUENCY_OPTIONS} disabled={!mounted} />
        <NumberField label="Počet let" value={values.years} onChange={change("years")} readOnly={!mounted} invalid={invalid.includes("years")} inputMode="numeric" maxLength={2} />
        <NumberField
          label="Očekávaný výnos za rok (%)"
          hint="Průměrný výnos, který pro výpočet předpokládáte. Je to předpoklad, ne předpověď."
          value={values.rate}
          onChange={change("rate")}
          readOnly={!mounted}
          invalid={invalid.includes("rate")}
          maxLength={6}
        />
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={czk(result.finalValue)}
            text={
              `Při počátečním vkladu ${czk(input.initial)} a vkladu ${czk(input.deposit)} ${FREQUENCY_WORDS[input.frequency]} s výnosem ${percent(input.annualReturnPct, 1)} ročně `
              + `budete mít za ${czechYears(input.years)} ${czk(result.finalValue)}. Vaše vklady dohromady tvoří ${czk(result.totalDeposited)} `
              + `a výnos ${czk(result.totalInterest)}, tedy ${percent(result.finalValue === 0 ? 0 : (result.totalInterest / result.finalValue) * 100, 0)} výsledné částky.`
            }
          />

          <StackedBarsChart
            rows={result.rows}
            title={`Hodnota vkladů na konci každého z ${input.years} let, rozdělená na vklady a výnos`}
            caption={`Každý sloupec je jeden rok, od 1. do ${input.years}. roku. Nejvyšší sloupec je ${czk(result.finalValue)}. Přesná čísla jsou v tabulce.`}
          />
          <Legend items={[
            { label: "Vaše vklady", color: SERIES_COLORS[0] },
            { label: "Výnos", color: SERIES_COLORS[1] },
            ...(hasLoss ? [{ label: "Ztráta oproti vkladům", dashed: true }] : []),
          ]} />

          <table className="calc-table">
            <caption>Vývoj po letech (hodnoty na konci roku)</caption>
            <thead>
              <tr><th scope="col">Rok</th><th scope="col">Vloženo celkem</th><th scope="col">Výnos celkem</th><th scope="col">Hodnota</th></tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.year}>
                  <th scope="row">{row.year}</th>
                  <td>{czk(row.deposited)}</td>
                  <td>{czk(row.interest)}</td>
                  <td>{czk(row.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcError>{ERRORS[result.error]}</CalcError>
      )}

      <h2>Jak se složené úročení počítá</h2>
      <p>
        Roční výnos se nejdřív převede na výnos jednoho období. Při měsíčních vkladech je to <code>(1 + r)^(1/12) − 1</code>, kde <code>r</code> je roční
        výnos jako desetinné číslo (6 % je 0,06). Díky tomu platí, že peníze, kterých se po celý rok nedotknete, vyrostou přesně o zadaných 6 %. Při
        čtvrtletních vkladech se místo dvanáctiny použije čtvrtina, při ročních celý rok.
      </p>
      <p>
        Zůstatek se pak v každém období změní podle vzorce <code>nový zůstatek = starý zůstatek × (1 + výnos období) + vklad</code>. Vklad se připisuje
        na konci období, takže se v něm ještě neúročí. Při nulovém výnosu je výsledek prostě součet všech vkladů.
      </p>

      <h2>Co kalkulačka nezohledňuje</h2>
      <ul>
        <li>
          <strong>Kolísání výnosu.</strong> Výnos je tu pevný průměr. Skutečný výnos akcií a ETF se rok od roku mění, někdy bývá záporný, a na výsledek má
          vliv i pořadí dobrých a špatných let. Zadaný výnos nic neslibuje.
        </li>
        <li>
          <strong>Poplatky a daně.</strong> Výsledek je před poplatky a před daněmi. Jak se poplatky sčítají za desítky let, ukáže
          {" "}<a href="/kalkulacky/dopad-poplatku/">kalkulačka dopadu poplatků</a>.
        </li>
        <li>
          <strong>Inflaci.</strong> Částka za dvacet let bude mít menší kupní sílu než stejná částka dnes.
        </li>
      </ul>

      <h2>Co dál</h2>
      <p>
        Až budete mít vlastní vklady a hodnotu účtu, spočítejte si skutečný roční výnos v <a href="/kalkulacky/xirr/">kalkulačce XIRR</a>. Portfyl
        podobné výpočty dělá přímo z vašich obchodů, rozložení a dividend na jednom místě: <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak počítáme" here instead of the landing. */}
    </>
  );
}
