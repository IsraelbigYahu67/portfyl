import UpgradePrompt from "../UpgradePrompt";
import PastDueBanner from "./PastDueBanner";
import TrialBanner from "./TrialBanner";

// The cloud edition's always-mounted chrome (see editions/cloud.jsx).
export default function CloudShell() {
  return (
    <>
      <PastDueBanner />
      <TrialBanner />
      <UpgradePrompt />
    </>
  );
}
