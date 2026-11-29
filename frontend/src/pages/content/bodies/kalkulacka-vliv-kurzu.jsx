import { useMemo, useState } from "react";
import { currencyImpact, currencyScenarios } from "../../../lib/calculators/currencyImpact";
import { parseDecimal } from "../../../lib/calculators/parse";
import { czk, fieldText, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, NumberField, useMounted } from "../calculators/ui";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// The worked example in the prerendered HTML: an investment of 100 000 Kč that
// returns 10 % in its own currency while the value of that currency against
// the crown falls by 5 %. Round percentages, no quoted exchange rate and no
// price of any asset: the amounts are an illustration.
const DEFAULTS = { returnPct: fieldText(10), rateChange: fieldText(-5), amount: "100000" };

const ERRORS = {
  return: "Výnos investice musí být číslo od −100 do 1 000 %, například 10 nebo −3,5.",
  rate: "Změna kurzu musí být číslo od −99 do 1 000 %, například 5 nebo −5. Zadejte procentní změnu, ne kurz.",
  amount: "Investovaná částka musí být číslo větší než 0 a nejvýše 1 000 000 000 Kč, například 100000.",
};

const INVALID_FIELDS = { return: ["returnPct"], rate: ["rateChange"], amount: ["amount"] };

export default function KalkulackaVlivKurzu() {
  const mounted = useMounted();
  const track = useCalculatorUsed("currency-impact", "cs");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    returnPct: parseDecimal(values.returnPct),
    rateChangePct: parseDecimal(values.rateChange),
    amount: parseDecimal(values.amount),
  }), [values]);
  const result = useMemo(() => currencyImpact(input), [input]);
  const scenarios = useMemo(() => currencyScenarios(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const field = (name, label, extra = {}) => (
    <NumberField label={label} value={values[name]} onChange={change(name)} readOnly={!mounted} invalid={invalid.includes(name)} {...extra} />
  );

  return (
    <>
      <p>
        Když investujete v cizí měně, váš výnos v korunách tvoří dvě věci: jak si investice vedla ve své měně a jak se mezitím změnila hodnota té měny
        vůči koruně. Zadejte výnos investice, procentní změnu kurzu a částku. Kalkulačka spočítá výnos v korunách a rozdělí ho na část z investice
        a část z kurzu. Nic se neposílá na server a nemusíte se registrovat.
      </p>
      <p>
        <strong>Toto je model s předpoklady, ne investiční rada ani doporučení.</strong> Zadané procenta jsou ilustrace, ne předpověď kurzu ani výnosu.
      </p>

      <h2>Spočítejte si vliv kurzu</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka vlivu měnového kurzu na výnos v korunách">
        {field("returnPct", "Výnos investice v cizí měně (%)", { hint: "Výnos před přepočtem na koruny. Záporné číslo je ztráta.", maxLength: 8 })}
        {field("rateChange", "Změna hodnoty cizí měny vůči koruně (%)", {
          hint: "Kladné číslo: koruna oslabila, cizí měna je dražší. Záporné číslo: koruna posílila, cizí měna je levnější. Zadáváte procentní změnu, ne kurz.",
          maxLength: 8,
        })}
        {field("amount", "Investovaná částka (Kč)", { hint: "Částka při nákupu přepočtená na koruny. Je jen ilustrační.", maxLength: 14 })}
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={percent(result.totalReturnPct, 1)}
            text={
              `Investice s výnosem ${percent(input.returnPct, 1)} ve své měně a změnou hodnoty té měny vůči koruně o ${percent(input.rateChangePct, 1)} `
              + `vynese v korunách ${percent(result.totalReturnPct, 1)}. Z ${czk(input.amount)} se stane ${czk(result.finalValue)}, rozdíl oproti vložené částce je ${czk(result.gain)}. `
              + `Z toho ${czk(result.investmentPart)} dává samotná investice a ${czk(result.rateEffect)} změna kurzu. `
              + `Výnosy se násobí, proto výsledek není prostý součet ${percent(input.returnPct + input.rateChangePct, 1)}.`
            }
          />

          <table className="calc-table">
            <caption>Rozklad výnosu v korunách</caption>
            <thead>
              <tr><th scope="col">Část</th><th scope="col">Částka</th><th scope="col">Z vložené částky</th></tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Z investice v cizí měně</th>
                <td>{czk(result.investmentPart)}</td>
                <td>{percent(input.returnPct, 1)}</td>
              </tr>
              <tr>
                <th scope="row">Ze změny kurzu</th>
                <td>{czk(result.rateEffect)}</td>
                <td>{percent((result.rateEffect / input.amount) * 100, 1)}</td>
              </tr>
              <tr>
                <th scope="row">Celkem v korunách</th>
                <td>{czk(result.gain)}</td>
                <td>{percent(result.totalReturnPct, 1)}</td>
              </tr>
            </tbody>
          </table>

          <table className="calc-table">
            <caption>Stejný výnos investice při jiné změně kurzu</caption>
            <thead>
              <tr><th scope="col">Změna hodnoty cizí měny</th><th scope="col">Výnos v korunách</th><th scope="col">Hodnota v korunách</th></tr>
            </thead>
            <tbody>
              {scenarios.map((row) => (
                <tr key={row.rateChangePct}>
                  <th scope="row">{percent(row.rateChangePct, 0)}</th>
                  <td>{percent(row.totalReturnPct, 1)}</td>
                  <td>{czk(row.finalValue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcError>{ERRORS[result.error]}</CalcError>
      )}

      <h2>Jak se vliv kurzu počítá</h2>
      <p>
        Hodnota v korunách je hodnota investice ve své měně vynásobená změnou kurzu. Z toho plyne vzorec{" "}
        <code>výnos v korunách = (1 + výnos investice) × (1 + změna kurzu) − 1</code>. V příkladu výše je to 1,10 × 0,95 − 1 = 4,5 %. Obě
        procenta se násobí, takže výsledek není jejich součet: u 10 % a −5 % by prostý součet dal 5 %, ale kurz působí i na část, kterou investice vydělala.
      </p>
      <p>
        Rozklad na dvě části je tento: část z investice je <code>částka × výnos investice</code> (zisk při původním kurzu) a část z kurzu je{" "}
        <code>částka × (1 + výnos investice) × změna kurzu</code> (kurz působí na celou vyrostlou hodnotu). Obě části dají dohromady přesně celkový výnos
        v korunách. Rozklad je konvence: kdybyste nejdřív započítali kurz a pak výnos, rozdělily by se stejná čísla jinak, součet by zůstal stejný.
      </p>

      <h2>Co kalkulačka nezohledňuje</h2>
      <ul>
        <li>
          <strong>Konkrétní kurzy.</strong> Nezadáváte kurz, ale procentní změnu, a kalkulačka nezná žádný skutečný kurz ani cenu. Měnu investice
          proto nemusíte vybírat, vzorec platí pro libovolnou cizí měnu.
        </li>
        <li>
          <strong>Poplatky za přeměnu měny.</strong> Zadaný výnos a kurz se berou jako čisté, bez poplatků brokera nebo banky. Jejich dopad spočítá{" "}
          <a href="/kalkulacky/dopad-poplatku/">kalkulačka dopadu poplatků</a>.
        </li>
        <li>
          <strong>Víc měn a čas.</strong> Kalkulačka řeší jednu měnu a jedno období, od nákupu do dne, k němuž procenta zadáváte. Nepočítá s tím, jak se kurz
          pohyboval mezi tím, ani s dalšími nákupy.
        </li>
      </ul>

      <h2>Co dál</h2>
      <p>
        Jak se výnos skládá v čase, si spočítáte v <a href="/kalkulacky/slozene-uroceni/">kalkulačce složeného úročení</a>. Roční výnos vlastních vkladů zjistíte
        v <a href="/kalkulacky/xirr/">kalkulačce XIRR</a>. Portfyl přepočítává investice v cizích měnách na koruny z vašich skutečných obchodů:{" "}
        <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak počítáme" here instead of the landing. */}
    </>
  );
}
