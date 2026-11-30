import { useEffect, useId, useState } from "react";
import "./Calculator.css";

// False in the build-time prerender and during hydration, true once the page
// runs in a browser. Fields are read-only until then, so a visitor without
// JavaScript never types into a form that cannot answer.
export function useMounted() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  return mounted;
}

// A labelled text field for a number. `inputMode="decimal"` brings up the
// numeric keypad on phones while still accepting a decimal comma. The unit
// belongs in the label ("Vklad (Kč)"), not in a decorative suffix.
export function NumberField({ label, hint, value, onChange, readOnly = false, invalid = false, inputMode = "decimal", maxLength = 14 }) {
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <div className="calc-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="text"
        inputMode={inputMode}
        autoComplete="off"
        spellCheck={false}
        maxLength={maxLength}
        value={value}
        readOnly={readOnly}
        aria-invalid={invalid || undefined}
        aria-describedby={hint ? hintId : undefined}
        onChange={(event) => onChange(event.target.value)}
      />
      {hint && <p className="calc-hint" id={hintId}>{hint}</p>}
    </div>
  );
}

export function DateField({ label, value, onChange, readOnly = false, invalid = false }) {
  const id = useId();
  return (
    <div className="calc-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="date"
        value={value}
        min="1990-01-01"
        max="2100-12-31"
        readOnly={readOnly}
        aria-invalid={invalid || undefined}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}

export function SelectField({ label, value, onChange, options, disabled = false }) {
  const id = useId();
  return (
    <div className="calc-field">
      <label htmlFor={id}>{label}</label>
      <select id={id} value={value} disabled={disabled} onChange={(event) => onChange(event.target.value)}>
        {options.map(([optionValue, optionLabel]) => <option key={optionValue} value={optionValue}>{optionLabel}</option>)}
      </select>
    </div>
  );
}

// An error is a sentence with a word in front, never a color alone.
export function CalcError({ children }) {
  return <p className="calc-error" role="alert"><strong>Zkontrolujte zadání.</strong> {children}</p>;
}

// The answer in one sentence, the way a person would say it. The prerendered
// HTML carries this sentence for the default inputs. `text` is one finished
// string (not JSX pieces), so the server and the browser render one text node
// and no whitespace between pieces can go missing.
export function CalcResult({ figure, text }) {
  return (
    <div className="calc-result" aria-live="polite">
      {figure && <p className="calc-figure-number" aria-hidden="true">{figure}</p>}
      <p>{text}</p>
    </div>
  );
}

export function Legend({ items }) {
  return (
    <ul className="calc-legend">
      {items.map(({ label, color, dashed }) => (
        <li key={label}>
          <span className={dashed ? "calc-swatch calc-swatch-dashed" : "calc-swatch"} style={dashed ? undefined : { background: color }} aria-hidden="true" />
          {label}
        </li>
      ))}
    </ul>
  );
}
