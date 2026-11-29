// English counterpart of the language-bound part of ui.jsx. The fields, the
// result block and the legend in ui.jsx carry no language of their own and are
// reused as they are; only the error prefix is words, so it lives here.
import "./Calculator.css";

// An error is a sentence with a word in front, never a color alone.
export function CalcErrorEn({ children }) {
  return <p className="calc-error" role="alert"><strong>Please check your input.</strong> {children}</p>;
}
