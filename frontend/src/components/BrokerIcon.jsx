import { Briefcase, Sparkles } from "lucide-react";
import trading212Icon from "../assets/brokers/trading212.png";
import ibkrIcon from "../assets/brokers/ibkr.png";
import etoroIcon from "../assets/brokers/etoro.png";
import degiroIcon from "../assets/brokers/degiro.png";
import xtbIcon from "../assets/brokers/xtb.png";

// The same broker pictures the onboarding broker picker shows
// (lib/onboardingBrokers.js). `broker` is a value of `portfolio.brokers`
// (backend/broker_sources.py): trading212, ibkr, etoro, degiro, xtb, demo, own.
const LOGOS = {
  trading212: trading212Icon,
  ibkr: ibkrIcon,
  etoro: etoroIcon,
  degiro: degiroIcon,
  xtb: xtbIcon,
};

export function primaryBroker(portfolio) {
  const brokers = portfolio?.brokers ?? [];
  return brokers.find((b) => LOGOS[b]) ?? brokers[0] ?? null;
}

export default function BrokerIcon({ broker, size = 32, className = "" }) {
  const logo = LOGOS[broker];
  if (logo) {
    return (
      <img
        src={logo}
        alt=""
        aria-hidden="true"
        data-broker={broker}
        width={size}
        height={size}
        style={{ width: size, height: size, boxShadow: "var(--clay-raise-sm, none)" }}
        className={`shrink-0 rounded-[10px] object-cover ${className}`}
      />
    );
  }
  return (
    <span
      aria-hidden="true"
      data-broker={broker ?? "none"}
      style={{ width: size, height: size, background: "var(--bg-subtle)", color: "var(--muted)" }}
      className={`inline-grid shrink-0 place-items-center rounded-[10px] ${className}`}
    >
      {broker === "demo" ? <Sparkles size={16} /> : <Briefcase size={16} />}
    </span>
  );
}
