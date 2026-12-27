import { isStaticDemo } from "./appHref.js";
import { DEMO_ALERT, DEMO_ENVIRONMENT_HEADER } from "./staticDemo.js";

export default function DemoBanner() {
  if (!isStaticDemo()) return null;
  return (
    <div className="rounded-md border-2 border-amber-500 bg-amber-950 px-3 py-3 text-amber-50">
      <p className="text-lg font-bold tracking-wide">{DEMO_ENVIRONMENT_HEADER}</p>
      <p className="mt-1 text-sm text-amber-100">
        Clickable walkthrough. Writes show an alert that says {DEMO_ALERT}. Paper
        is still the record.
      </p>
    </div>
  );
}
