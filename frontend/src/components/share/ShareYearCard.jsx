import { useId, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Share2 } from "lucide-react";

import { fetchPerformance } from "../../api";
import { useOptionalAnalytics } from "../../analytics/AnalyticsProvider";
import { useT } from "../../i18n/I18nProvider";
import { formatMoney } from "../../lib/format";
import { Modal } from "../ui/Modal";
import Toggle from "../ui/Toggle";
import { canShareFile, downloadBlob, shareFile, svgDataUrl, svgToPngBlob } from "./cardImage";
import {
  YEAR_CARD_SIZE,
  buildYearCardModel,
  buildYearCardSvg,
  countDividendPayouts,
  yearCardShareUrl,
  yearReturnPct,
} from "./yearCard";

// The event needs its entry in analytics/eventContract.js (owned by the
// calculators workstream). Until that entry exists, capture() drops it silently.
const SHARE_CARD_CREATED = "share_card_created";

function canShareImages() {
  try {
    return canShareFile(new File([""], "portfyl.png", { type: "image/png" }));
  } catch {
    return false;
  }
}

/**
 * "Share your year": a button that opens a preview of a 1080x1350 picture of
 * the year (return in %, dividend payouts, top weights) and lets the user
 * download it or share it. The picture is drawn in the browser; nothing is
 * uploaded. Amounts are off until the user switches them on.
 *
 * The caller passes what the Dashboard already loaded. Only the year-to-date
 * performance series is requested here, and only once the dialog is open (it
 * shares the Dashboard's ["performance", currency, "YTD"] cache entry).
 */
export default function ShareYearCard({ holdings = [], summary = null, currency, dividendForecast = null, dividendsReceived = null }) {
  const t = useT();
  const analytics = useOptionalAnalytics();
  const titleId = useId();
  const openerRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [withAmounts, setWithAmounts] = useState(false);
  const [busy, setBusy] = useState(null); // "download" | "share" | null
  const [error, setError] = useState(null);
  const [canShare, setCanShare] = useState(false);
  const year = new Date().getFullYear();

  const { data: ytd, isLoading: ytdLoading } = useQuery({
    queryKey: ["performance", currency, "YTD"],
    queryFn: () => fetchPerformance(currency, "ytd"),
    enabled: open,
    retry: false,
  });

  const svg = useMemo(() => {
    const model = buildYearCardModel({
      year,
      returnPct: yearReturnPct(ytd),
      dividendCount: countDividendPayouts(dividendForecast),
      holdings,
      amounts: withAmounts
        ? {
            value: Number.isFinite(summary?.total_value) ? formatMoney(summary.total_value, currency) : null,
            dividends: Number.isFinite(dividendsReceived) && dividendsReceived > 0 ? formatMoney(dividendsReceived, currency) : null,
          }
        : null,
    });
    return buildYearCardSvg(model, {
      title: t("My year in Portfyl"),
      returnLabel: t("Return in {year}", { year }),
      payoutsLabel: t("Dividend payouts"),
      weightsLabel: t("Top holdings by weight"),
      otherLabel: t("Other"),
      valueLabel: t("Portfolio value"),
      dividendsLabel: t("Dividends received"),
      note: t("Not investment advice"),
    });
    // t changes with the language; the rest are the card's inputs.
  }, [year, ytd, dividendForecast, holdings, withAmounts, summary, currency, dividendsReceived, t]);

  if (!holdings.length) return null;

  const openDialog = () => {
    setError(null);
    setCanShare(canShareImages());
    setOpen(true);
  };
  const closeDialog = () => {
    setOpen(false);
    openerRef.current?.focus();
  };

  const recordCreated = () => {
    // Only flags and a fixed kind: never a number, ticker or amount.
    analytics?.capture(SHARE_CARD_CREATED, { kind: "year", with_amounts: withAmounts });
  };

  const makeFile = async () => {
    const blob = await svgToPngBlob(svg, YEAR_CARD_SIZE);
    return new File([blob], `portfyl-year-${year}.png`, { type: "image/png" });
  };

  const download = async () => {
    setBusy("download");
    setError(null);
    try {
      const file = await makeFile();
      downloadBlob(file, file.name);
      recordCreated();
    } catch {
      setError(t("Couldn't create the image. Please try again."));
    } finally {
      setBusy(null);
    }
  };

  const share = async () => {
    setBusy("share");
    setError(null);
    try {
      const file = await makeFile();
      const result = await shareFile(file, {
        title: t("My year in Portfyl"),
        text: t("My year in Portfyl"),
        url: yearCardShareUrl(year),
      });
      if (result === "shared") recordCreated();
    } catch {
      setError(t("Couldn't share the image. Download it and share the file instead."));
    } finally {
      setBusy(null);
    }
  };

  return (
    <>
      <button
        ref={openerRef}
        type="button"
        onClick={openDialog}
        className="btn-ghost flex items-center gap-2 text-sm"
      >
        <Share2 size={14} aria-hidden="true" />
        {t("Share your year")}
      </button>
      <Modal open={open} onClose={closeDialog} titleId={titleId} className="max-w-lg">
        <div className="space-y-4 p-1">
          <div>
            <h2 id={titleId} className="text-lg font-bold">{t("My year in Portfyl")}</h2>
            <p className="mt-1 text-sm text-muted">
              {t("A picture of your year to post anywhere. It is made on your device and never uploaded.")}
            </p>
          </div>

          <img
            src={svgDataUrl(svg)}
            alt={t("Preview of your year card")}
            width={YEAR_CARD_SIZE.width}
            height={YEAR_CARD_SIZE.height}
            className="mx-auto block max-h-[50vh] w-auto max-w-full rounded-2xl"
            style={{ aspectRatio: `${YEAR_CARD_SIZE.width} / ${YEAR_CARD_SIZE.height}` }}
          />

          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-semibold text-ink">{t("Show amounts")}</p>
              <p className="text-xs text-muted">
                {t("Off by default: the card then shows percentages and weights only.")}
              </p>
            </div>
            <Toggle checked={withAmounts} onChange={setWithAmounts} aria-label={t("Show amounts")} />
          </div>

          {ytdLoading && <p role="status" className="text-xs text-muted">{t("Calculating your return…")}</p>}
          {error && <p role="alert" className="text-sm text-loss">{error}</p>}

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button type="button" onClick={closeDialog} className="btn-ghost min-h-11 text-sm">
              {t("Close")}
            </button>
            {canShare && (
              <button
                type="button"
                onClick={share}
                disabled={busy !== null || ytdLoading}
                className="btn-ghost flex min-h-11 items-center gap-2 text-sm disabled:opacity-60"
              >
                <Share2 size={14} aria-hidden="true" />
                {t("Share")}
              </button>
            )}
            <button
              type="button"
              onClick={download}
              disabled={busy !== null || ytdLoading}
              className="btn-primary flex min-h-11 items-center gap-2 text-sm disabled:opacity-60"
            >
              <Download size={14} aria-hidden="true" />
              {t("Download image")}
            </button>
          </div>
        </div>
      </Modal>
    </>
  );
}
