import { useMemo, useRef, useState } from "react";
import { readDepositRows, xirrFromDeposits } from "../../../lib/calculators/xirr";
import { parseDecimal } from "../../../lib/calculators/parse";
import { czk, czechDate, percent } from "../../../lib/calculators/format";
import { CalcError, CalcResult, DateField, NumberField, useMounted } from "../calculators/ui";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// The worked example in the prerendered HTML: four made-up deposits and a
// made-up value of the account on one day. Fixed dates, so the server and the
// browser always render the same page.
const DEFAULT_ROWS = [
  { id: 1, date: "2022-01-17", amount: "100000" },
  { id: 2, date: "2022-07-15", amount: "20000" },
  { id: 3, date: "2023-03-14", amount: "30000" },
  { id: 4, date: "2024-02-12", amount: "25000" },
];
const DEFAULT_END = { date: "2026-11-02", value: "230000" };
const MAX_ROWS = 40;

const ERRORS = {
  no_deposits: "Zadejte alespoň jeden vklad s datem a částkou.",
  invalid_date: "Zkontrolujte data: musí to být skutečná data mezi lety 1990 a 2100.",
  invalid_amount: "Zkontrolujte částky: musí to být čísla.",
  too_few: "Zadejte alespoň jeden vklad a hodnotu účtu.",
  end_value: "Hodnota účtu musí být větší než nula. Při úplné ztrátě vložených peněz je výnos −100 %.",
  end_before_deposit: "Datum hodnoty účtu nesmí být dřív než nejpozdější vklad.",
  no_sign_change: "Roční výnos nejde určit, když peníze míří jen jedním směrem. Potřebujeme vklady (peníze dovnitř) i kladnou hodnotu účtu (peníze ven). Zkontrolujte, zda nejsou všechny vklady zadané jako záporné.",
  no_time_span: "Všechny položky mají stejné datum, takže roční výnos nejde určit. Přidejte vklad z dřívějšího data.",
  no_convergence: "Pro tato čísla se roční výnos nepodařilo spolehlivě najít. Zkontrolujte částky a data.",
};

export default function KalkulackaXirr() {
  const mounted = useMounted();
  const track = useCalculatorUsed("xirr", "cs");
  const nextId = useRef(DEFAULT_ROWS.length + 1);
  const [rows, setRows] = useState(DEFAULT_ROWS);
  const [end, setEnd] = useState(DEFAULT_END);

  const changeRow = (id, name) => (value) => {
    track();
    setRows((current) => current.map((row) => (row.id === id ? { ...row, [name]: value } : row)));
  };
  const changeEnd = (name) => (value) => {
    track();
    setEnd((current) => ({ ...current, [name]: value }));
  };
  const addRow = () => {
    track();
    setRows((current) => (current.length >= MAX_ROWS ? current : [...current, { id: nextId.current++, date: "", amount: "" }]));
  };
  const removeRow = (id) => {
    track();
    setRows((current) => (current.length > 1 ? current.filter((row) => row.id !== id) : current));
  };

  const { deposits, invalidRows } = useMemo(() => readDepositRows(rows), [rows]);
  const endValue = parseDecimal(end.value);
  const result = useMemo(
    () => (invalidRows.length > 0 ? null : xirrFromDeposits({ deposits, endDate: end.date, endValue })),
    [invalidRows, deposits, end.date, endValue],
  );
  // Deposits are checked row by row above, so these three can only concern the end date and value.
  const endInvalid = Boolean(result && !result.ok && ["end_value", "end_before_deposit", "invalid_date"].includes(result.error));

  return (
    <>
      <p>
        XIRR je roční výnos, který bere v úvahu, kdy přesně jste peníze vložili. Hodí se, když jste investovali postupně a nestačí vám prostý
        poměr zisku ke vkladům. Zadejte data a částky svých vkladů a hodnotu účtu k jednomu dni a kalkulačka spočítá, jakým ročním výnosem by
        stejné vklady musely růst, aby dospěly na tuto hodnotu. Nic se neposílá na server a nemusíte se registrovat.
      </p>

      <h2>Zadejte vklady a hodnotu účtu</h2>
      <form className="calc-form calc-form-single" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Kalkulačka XIRR">
        <ul className="calc-rows">
          {rows.map((row, index) => (
            <li key={row.id} className="calc-row">
              <DateField label={`Datum (vklad ${index + 1})`} value={row.date} onChange={changeRow(row.id, "date")} readOnly={!mounted} invalid={invalidRows.includes(index + 1)} />
              <NumberField label={`Částka (vklad ${index + 1}, Kč)`} value={row.amount} onChange={changeRow(row.id, "amount")} readOnly={!mounted} invalid={invalidRows.includes(index + 1)} />
              <button type="button" className="calc-button" onClick={() => removeRow(row.id)} disabled={!mounted || rows.length <= 1} aria-label={`Odebrat vklad ${index + 1}`}>
                Odebrat
              </button>
            </li>
          ))}
        </ul>
        <div className="calc-actions">
          <button type="button" className="calc-button" onClick={addRow} disabled={!mounted || rows.length >= MAX_ROWS}>Přidat vklad</button>
        </div>
        <p className="calc-hint">Kladná částka je vklad, záporná výběr (třeba vyplacená dividenda, kterou jste neinvestovali).</p>
        <div className="calc-row calc-row-end">
          <DateField label="Datum hodnoty účtu" value={end.date} onChange={changeEnd("date")} readOnly={!mounted} invalid={endInvalid} />
          <NumberField label="Hodnota účtu k tomuto dni (Kč)" value={end.value} onChange={changeEnd("value")} readOnly={!mounted} invalid={endInvalid} />
        </div>
      </form>

      {invalidRows.length > 0 && (
        <CalcError>
          {invalidRows.length === 1 ? `Vklad ${invalidRows[0]}` : `Vklady ${invalidRows.join(", ")}`}: doplňte skutečné datum a částku, která není nula. Prázdný vklad se
          přeskočí, stačí ho nechat úplně prázdný.
        </CalcError>
      )}
      {result && !result.ok && <CalcError>{ERRORS[result.error]}</CalcError>}

      {result?.ok && (
        <>
          <CalcResult
            figure={`${percent(result.ratePct, 1)} ročně`}
            text={
              `Roční výnos (XIRR) z těchto vkladů je ${percent(result.ratePct, 1)}. Celkem jste vložili ${czk(result.totalIn)}`
              + `${result.totalOut > 0 ? `, vybrali ${czk(result.totalOut)}` : ""} a hodnota účtu k ${czechDate(end.date)} je ${czk(endValue)}, což znamená `
              + `${result.profit >= 0 ? "zisk" : "ztrátu"} ${czk(Math.abs(result.profit))}.`
              + `${result.shortPeriod ? " Celé období je kratší než rok, takže roční přepočet je jen orientační a malé rozdíly v číslech ho hodně mění." : ""}`
            }
          />

          <table className="calc-table">
            <caption>Zadané položky</caption>
            <thead>
              <tr><th scope="col">Datum</th><th scope="col">Co to je</th><th scope="col">Částka</th></tr>
            </thead>
            <tbody>
              {deposits.map((deposit, index) => (
                <tr key={`${deposit.date}-${index}`}>
                  <th scope="row">{czechDate(deposit.date)}</th>
                  <td>{deposit.amount > 0 ? "Vklad" : "Výběr"}</td>
                  <td>{czk(Math.abs(deposit.amount))}</td>
                </tr>
              ))}
              <tr>
                <th scope="row">{czechDate(end.date)}</th>
                <td>Hodnota účtu</td>
                <td>{czk(endValue)}</td>
              </tr>
            </tbody>
          </table>
        </>
      )}

      <h2>Jak se XIRR počítá</h2>
      <p>
        XIRR je takový roční výnos <code>r</code>, při kterém se všechny peníze, které šly z vaší kapsy a do ní, vyruší. Každá položka se přepočítá
        na společné datum podle toho, kolik dní od prvního vkladu uplynulo: <code>součet částek ÷ (1 + r)^(dny ÷ 365) = 0</code>. Vklady
        jsou záporné (peníze odcházejí), výběry a hodnota účtu na konci kladné. Stejnou definici používají i tabulkové procesory.
      </p>
      <p>
        Rovnici nejde vyřešit jednoduchým vzorcem, proto ji kalkulačka hledá postupným zužováním (půlením intervalu), dokud se hodnota neodchýlí
        od nuly zanedbatelně. Pokud peníze míří jen jedním směrem, žádné řešení neexistuje a kalkulačka místo čísla ukáže chybu.
      </p>

      <h2>Na co si dát pozor</h2>
      <ul>
        <li>
          <strong>XIRR závisí na načasování vkladů.</strong> Dva lidé se stejným fondem mohou mít jiný XIRR, protože vkládali v jiné dny. Měří váš
          výsledek, ne výkon samotného fondu.
        </li>
        <li>
          <strong>Krátké období.</strong> Pod rok se výsledek přepočítává na roční a malé rozdíly v číslech ho silně mění, proto ho berte jen orientačně.
        </li>
        <li>
          <strong>Hodnota účtu.</strong> Zadejte hodnotu po všech poplatcích, tak jak ji vidíte u svého zprostředkovatele, a v jedné měně. Kalkulačka s měnami
          nepracuje.
        </li>
      </ul>
      {/* TODO(S10): when the TWR vs XIRR explainer is registered, link it here ("Čím se XIRR liší od TWR"). */}

      <h2>Co dál</h2>
      <p>
        Jak se vaše vklady zhodnotí při pevném výnosu, ukáže <a href="/kalkulacky/slozene-uroceni/">kalkulačka složeného úročení</a>, kolik z výnosu
        odnesou poplatky <a href="/kalkulacky/dopad-poplatku/">kalkulačka dopadu poplatků</a>. Portfyl počítá výkonnost z vašich skutečných obchodů a
        načte je z importu nebo ze synchronizace: <a href="/#funkce">vyzkoušejte živé ukázky</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "Jak Portfyl počítá výkonnost" here instead of the landing. */}
    </>
  );
}
