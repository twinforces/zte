import { patchKeyPath, valueForKeyPath } from "./keyPath.js";
import { typeFromField } from "./uiTypes.js";

/** Bind a typed field to a model. HTML is always a string; the type converts. */
export default function KvcField({
  model,
  setModel,
  fieldName,
  field,
  type,
  label,
  required,
  className = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700",
}) {
  const ui = type || typeFromField(field);
  const raw = valueForKeyPath(model, fieldName);
  const input = ui.toInput(raw);
  const err = ui.validate(ui.fromInput(input));
  const shownLabel = label || field?.label || fieldName;

  function commit(nextRaw) {
    const parsed = ui.fromInput(nextRaw);
    setModel(patchKeyPath(model, fieldName, parsed));
  }

  if (ui.widget === "select") {
    return (
      <label className="block text-sm text-slate-300">
        {shownLabel}
        <select
          className={`mt-1 ${className}`}
          value={input}
          required={required || field?.required}
          onChange={(e) => commit(e.target.value)}
        >
          {(ui.values || []).map((v) => (
            <option key={v.value} value={v.value}>
              {v.label}
            </option>
          ))}
        </select>
        {err ? <span className="text-xs text-amber-400">{err}</span> : null}
      </label>
    );
  }
  if (ui.widget === "checkbox") {
    return (
      <label className="flex items-center gap-2 text-sm text-slate-300">
        <input
          type="checkbox"
          checked={Boolean(raw)}
          onChange={(e) => commit(e.target.checked ? "true" : "false")}
        />
        {shownLabel}
      </label>
    );
  }
  return (
    <label className="block text-sm text-slate-300">
      {shownLabel}
      <input
        className={`mt-1 ${className}`}
        type={ui.widget === "number" ? "number" : "text"}
        value={input}
        required={required || field?.required}
        onChange={(e) => commit(e.target.value)}
      />
      {err ? <span className="text-xs text-amber-400">{err}</span> : null}
    </label>
  );
}
