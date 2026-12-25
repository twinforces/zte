import { isStaticDemo } from "./appHref.js";

export default function DemoBanner() {
  if (!isStaticDemo()) return null;
  return (
    <p className="rounded-md border border-amber-700 bg-amber-950/50 px-3 py-2 text-sm text-amber-100">
      Clickable walkthrough. Writes show an alert that says (this is just a demo).
      Not a live election. Paper is still the record.
    </p>
  );
}
