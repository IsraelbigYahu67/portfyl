import { useId } from "react";
import "./Calculator.css";

// Two small charts drawn as plain SVG: they render the same on the server (the
// prerender) and in the browser, need no measuring and no chart library, and
// use only the Clay chart series from the page root (--chart-1, --chart-2, in
// that order). The SVG holds no text, so nothing shrinks below 12px on a phone;
// the figcaption and the table next to the chart carry the numbers.

export const SERIES_COLORS = Object.freeze(["var(--chart-1)", "var(--chart-2)"]);

const WIDTH = 640;
const HEIGHT = 280;
const PAD = { left: 6, right: 6, top: 12, bottom: 6 };
const GRID_LINES = 4;

const round = (value) => Math.round(value * 100) / 100;

function Grid() {
  const lines = [];
  for (let i = 0; i <= GRID_LINES; i += 1) {
    const y = round(PAD.top + ((HEIGHT - PAD.top - PAD.bottom) * i) / GRID_LINES);
    lines.push(<line key={i} x1={PAD.left} x2={WIDTH - PAD.right} y1={y} y2={y} className="calc-grid" vectorEffect="non-scaling-stroke" />);
  }
  return <g aria-hidden="true">{lines}</g>;
}

function Frame({ title, caption, children }) {
  const titleId = useId();
  return (
    <figure className="calc-chart">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-labelledby={titleId}>
        <title id={titleId}>{title}</title>
        <Grid />
        {children}
      </svg>
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

/**
 * One stacked bar per year: what you put in (series 1) and what it earned (series 2).
 * A year in which the balance is below the deposits shows only the balance,
 * with a dashed outline up to the deposits for the part that was lost.
 * @param {{ rows: Array<{ deposited: number, balance: number }>, title: string, caption: string }} props
 */
export function StackedBarsChart({ rows, title, caption }) {
  const innerWidth = WIDTH - PAD.left - PAD.right;
  const innerHeight = HEIGHT - PAD.top - PAD.bottom;
  const top = Math.max(...rows.map((row) => Math.max(row.balance, row.deposited)), 1);
  const slot = innerWidth / rows.length;
  const barWidth = slot * 0.72;
  const radius = Math.min(4, barWidth / 3);
  const y = (value) => PAD.top + innerHeight - (value / top) * innerHeight;
  return (
    <Frame title={title} caption={caption}>
      {rows.map((row, index) => {
        const x = round(PAD.left + slot * index + (slot - barWidth) / 2);
        const own = Math.min(row.balance, row.deposited);
        const earned = Math.max(row.balance - row.deposited, 0);
        const lost = Math.max(row.deposited - row.balance, 0);
        return (
          <g key={index}>
            <rect x={x} y={round(y(own))} width={round(barWidth)} height={round(Math.max(innerHeight - (y(own) - PAD.top), 0))} rx={radius} fill={SERIES_COLORS[0]} />
            {earned > 0 && <rect x={x} y={round(y(own + earned))} width={round(barWidth)} height={round(y(own) - y(own + earned))} rx={radius} fill={SERIES_COLORS[1]} />}
            {lost > 0 && <rect x={x} y={round(y(row.deposited))} width={round(barWidth)} height={round(y(own) - y(row.deposited))} rx={radius} className="calc-lost" vectorEffect="non-scaling-stroke" />}
          </g>
        );
      })}
    </Frame>
  );
}

/**
 * One or two lines over the years. With two, the first series is the "reference" and the
 * second the one to compare; with one, the line uses the first series color.
 * @param {{ points: Array<{ [key: string]: number }>, keys: [string] | [string, string], title: string, caption: string }} props
 */
export function TwoLinesChart({ points, keys, title, caption }) {
  const innerWidth = WIDTH - PAD.left - PAD.right;
  const innerHeight = HEIGHT - PAD.top - PAD.bottom;
  const top = Math.max(...points.flatMap((point) => keys.map((key) => point[key])), 1);
  const x = (index) => PAD.left + (innerWidth * index) / Math.max(points.length - 1, 1);
  const y = (value) => PAD.top + innerHeight - (Math.max(value, 0) / top) * innerHeight;
  const path = (key) => points.map((point, index) => `${round(x(index))},${round(y(point[key]))}`).join(" ");
  return (
    <Frame title={title} caption={caption}>
      {keys.map((key, index) => (
        <polyline key={key} points={path(key)} fill="none" stroke={SERIES_COLORS[index]} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      ))}
    </Frame>
  );
}
