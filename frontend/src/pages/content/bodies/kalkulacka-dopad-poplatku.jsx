import { useMemo, useState } from "react";
import { feeImpact, FEE_LIMITS } from "../../../lib/calculators/feeImpact";
import { parseDecimal, parseInteger } from "../../../lib/calculators/parse";
import { czk, czechYears, fieldText, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, Legend, NumberField, useMounted } from "../calculators/ui";
import { SERIES_COLORS, TwoLinesChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// The worked example in the prerendered HTML: 100 000 Kč at the start, 5 000 Kč
// a month, 20 years, 6 % a year before costs. The fee values are an
// illustration of typical sizes, not any provider's price list.
const DEFAULTS = {
  initial: "100000", deposit: "5000", years: "20", gross: fieldText(6), ter: fieldText(0.4), platform: fieldText(0.2), fx: fieldText(0.15),
};

const ERRORS = {
  initial: "Počáteční vklad musí být číslo od 0 do 1 000 000 000 Kč, například 100000.",
  deposit: "Měsíční vklad musí být číslo od 0 do 1 000 000 000 Kč, například 5000.",
  years: `Počet let musí být celé číslo od 1 do ${FEE_LIMITS.maxYears}.`,
  return: "Výnos před poplatky musí být číslo od −50 do 50 %, například 6 nebo 6,5.",
  ter: "Poplatek fondu (TER) musí být číslo od 0 do 10 %, například 0,2.",
  platform: "Roční poplatek platformy musí být číslo od 0 do 10 %, například 0,25.",
  fx: "Poplatek za přeměnu měny musí být číslo od 0 do 10 %, například 0,15.",
  nothing_invested: "Zadejte počáteční vklad nebo měsíční vklad větší než nula.",
};

const INVALID_FIELDS = {
  initial: ["initial"], deposit: ["deposit"], years: ["years"], return: ["gross"], ter: ["ter"], platform: ["platform"], fx: ["fx"],
  nothing_invested: ["initial", "deposit"],
};

export default function KalkulackaDopadPoplatku() {
  const mounted = useMounted();
  const track = useCalculatorUsed("fee-impact", "cs");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    initial: parseDecimal(values.initial),
    monthlyDeposit: parseDecimal(values.deposit),
    years: parseInteger(values.years),
    grossReturnPct: parseDecimal(values.gross),
    terPct: parseDecimal(values.ter),
    platformFeePct: parseDecimal(values.platform),
    fxFeePct: parseDecimal(values.fx),
  }), [values]);
  const result = useMemo(() => feeImpact(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const field = (name, label, extra = {}) => (
    <NumberField label={label} value={values[name]} onChange={change(name)} readOnly={!mounted} invalid={invalid.includes(name)} {...extra} />
  );

  return (
    <>
      <p>
        Poplatky z investic vypadají v jednom roce nepatrně, jenže se počítají z celého majetku rok za rokem a odnášejí i výnos, který by z nich
        jinak vznikl. Zadejte, kolik investujete, a poplatky, které platíte nebo zvažujete. Kalkulačka porovná dvě cesty se stejnými vklady:
        bez poplatků a s nimi. Nic se neposílá na server a nemusíte se registrovat.
      </p>

      <h2>Spočítejte si dopad poplatků</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka dopadu poplatků">
        {field("initial", "Počáteční vklad (Kč)")}
        {field("deposit", "Vklad každý měsíc (Kč)")}
        {field("years", "Počet let", { inputMode: "numeric", maxLength: 2 })}
        {field("gross", "Výnos před poplatky za rok (%)", { hint: "Předpoklad pro výpočet, ne předpověď.", maxLength: 6 })}
        {field("ter", "Poplatek fondu TER za rok (%)", { hint: "Celková nákladovost ETF nebo fondu, najdete ji v jeho dokumentu s klíčovými informacemi.", maxLength: 6 })}
        {field("platform", "Poplatek platformy za rok (%)", { hint: "Správa nebo vedení účtu v procentech z majetku. Bez takového poplatku zadejte 0.", maxLength: 6 })}
        {field("fx", "Poplatek za přeměnu měny (%)", { hint: "Strhává se z každého vkladu, který se mění na jinou měnu. Pokud nic nepřevádíte, zadejte 0.", maxLength: 6 })}
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={czk(result.lost)}
            text={
              `Při výnosu ${percent(input.grossReturnPct, 1)} ročně před poplatky a vkladech ${czk(input.monthlyDeposit)} měsíčně po počáteční částce ${czk(input.initial)} byste `
              + `za ${czechYears(input.years)} bez poplatků měli ${czk(result.finalWithoutFees)}. S poplatky z tohoto zadání je to ${czk(result.finalWithFees)}. `
              + `Na poplatcích a na výnosu, který by z nich jinak vznikl, tak přijdete o ${czk(result.lost)}, tedy o ${percent(result.lostPct, 1)} hodnoty bez poplatků. `
              + `Vloženo je v obou případech ${czk(result.invested)}.`
            }
          />

          <TwoLinesChart
            points={result.points}
            keys={["withoutFees", "withFees"]}
            title={`Hodnota investice po letech: bez poplatků a s poplatky, od roku 0 do roku ${input.years}`}
            caption={`Dvě čáry od začátku do ${input.years}. roku. Na konci je rozdíl mezi nimi ${czk(result.lost)}. Přesná čísla jsou v tabulce.`}
          />
          <Legend items={[
            { label: "Bez poplatků", color: SERIES_COLORS[0] },
            { label: "S poplatky", color: SERIES_COLORS[1] },
          ]} />

          <table className="calc-table">
            <caption>Vývoj po letech (hodnoty na konci roku)</caption>
            <thead>
              <tr><th scope="col">Rok</th><th scope="col">Bez poplatků</th><th scope="col">S poplatky</th><th scope="col">Rozdíl</th></tr>
            </thead>
            <tbody>
              {result.points.slice(1).map((point) => (
                <tr key={point.year}>
                  <th scope="row">{point.year}</th>
                  <td>{czk(point.withoutFees)}</td>
                  <td>{czk(point.withFees)}</td>
                  <td>{czk(point.lost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcError>{ERRORS[result.error]}</CalcError>
      )}

      <h2>Jak se dopad poplatků počítá</h2>
      <p>
        Obě cesty mají stejné vklady a stejný výnos před poplatky. Cesta s poplatky má navíc dva zásahy. Za prvé se roční výnos sníží o poplatek fondu
        a o poplatek platformy: <code>výnos po poplatcích = výnos před poplatky − TER − poplatek platformy</code>. Za druhé se z počátečního vkladu a z každého měsíčního
        vkladu strhne poplatek za přeměnu měny, takže se investuje jen <code>vklad × (1 − poplatek za přeměnu)</code>.
      </p>
      <p>
        Oba růsty se počítají stejně jako v <a href="/kalkulacky/slozene-uroceni/">kalkulačce složeného úročení</a>: roční výnos se převede na měsíční a
        vklad se připisuje na konci měsíce. Rozdíl mezi cestami na konci je částka, kterou poplatky stojí. Protože se poplatek bere z rostoucího majetku, je rozdíl
        za dlouhou dobu mnohem větší než součet jednotlivých poplatků.
      </p>

      <h2>Co kalkulačka nezohledňuje</h2>
      <ul>
        <li>
          <strong>Co je v ceně fondu.</strong> Poplatek TER si fond strhává průběžně z majetku, takže výnos, který vidíte u ETF, už je po něm. Do
          kalkulačky proto zadávejte výnos před TER, jinak by se poplatek započítal dvakrát.
        </li>
        <li>
          <strong>Další náklady.</strong> Obchodní poplatky, poplatek za přeměnu měny při prodeji a výběru, rozdíly mezi nákupní a prodejní cenou a
          daně v kalkulačce nejsou. Skutečné ceny najdete vždy v aktuálním sazebníku svého zprostředkovatele.
        </li>
        <li>
          <strong>Kolísání výnosu.</strong> Výnos je tu pevný průměr. Skutečný výnos se rok od roku mění a zadaná hodnota není předpověď.
        </li>
      </ul>

      <h2>Co dál</h2>
      <p>
        Růst vkladů bez poplatků si můžete spočítat v <a href="/kalkulacky/slozene-uroceni/">kalkulačce složeného úročení</a>, skutečný roční výnos vašich
        vkladů v <a href="/kalkulacky/xirr/">kalkulačce XIRR</a>. Portfyl počítá výkonnost a dividendy z vašich skutečných obchodů:{" "}
        <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak počítáme" here instead of the landing. */}
    </>
  );
}
