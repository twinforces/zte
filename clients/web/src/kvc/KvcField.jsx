import { useState } from "react";
import { patchKeyPath, valueForKeyPath } from "./keyPath.js";
import { typeFromField } from "./uiTypes.js";

/** Bind a typed field to a model. HTML is always a string; the type converts.
 * Skyport FormRow: required star, info bubble, placeholder, subText, errors on blur.
 */
export default function KvcField({
  model,
  setModel,
  fieldName,
  field,
  type,
  label,
  required,
  action,
  className = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700",
}) {
  const ui = type || typeFromField(field);
  const raw = valueForKeyPath(model, fieldName);
  const input = ui.toInput(raw);
  const isRequired = required || field?.required || ui.required;
  const shownLabel = label || ui.getLabel() || field?.label || fieldName;
  const placeholder = ui.getPlaceholder();
  const subText = ui.getSubText();
  const infoContent = ui.getInfoContent();
  const infoTitle = ui.getInfoTitle();
  const rightLabel = ui.getRightLabel();
  const [touched, setTouched] = useState(false);
  const [openInfo, setOpenInfo] = useState(false);
  const [liveError, setLiveError] = useState(null);
  const code = ui.validate(ui.fromInput(input));
  const shownCode = liveError !== null ? liveError : touched ? code : null;
  const err = ui.errorMessage(shownCode);

  function commit(nextRaw) {
    const parsed = ui.fromInput(nextRaw);
    setModel(patchKeyPath(model, fieldName, parsed));
    if (touched) setLiveError(ui.validate(parsed));
  }

  function onBlur(e) {
    const formatted = ui.blurFormat(e.target.value);
    const parsed = ui.fromInput(formatted);
    setModel(patchKeyPath(model, fieldName, parsed));
    setTouched(true);
    setLiveError(ui.validate(parsed));
  }

  const labelRow = (
    <span className="flex items-center gap-1">
      {shownLabel}
      {isRequired ? (
        <span className="text-amber-400" aria-hidden="true">
          *
        </span>
      ) : null}
      {infoContent ? (
        <button
          type="button"
          className="rounded-full px-1 text-xs text-sky-300 ring-1 ring-sky-800"
          aria-label={`Help: ${infoTitle}`}
          aria-expanded={openInfo}
          onClick={() => setOpenInfo((v) => !v)}
        >
          i
        </button>
      ) : null}
    </span>
  );

  const help = (
    <>
      {openInfo && infoContent ? (
        <div className="mt-1 rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-200">
          <div className="font-medium text-sky-200">{infoTitle}</div>
          <p className="mt-0.5">{infoContent}</p>
        </div>
      ) : null}
      {subText ? <p className="mt-1 text-xs text-slate-400">{subText}</p> : null}
      {err ? (
        <span className="mt-1 block text-xs text-amber-400" role="alert">
          {err}
        </span>
      ) : null}
    </>
  );

  if (ui.widget === "select") {
    return (
      <label className="block text-sm text-slate-300">
        {labelRow}
        <select
          className={`mt-1 ${className}`}
          value={input}
          required={isRequired}
          onChange={(e) => commit(e.target.value)}
          onBlur={onBlur}
        >
          {(ui.values || []).map((v) => (
            <option key={v.value} value={v.value}>
              {v.label}
            </option>
          ))}
        </select>
        {help}
      </label>
    );
  }
  if (ui.widget === "checkbox") {
    return (
      <label className="flex flex-col gap-1 text-sm text-slate-300">
        <span className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={Boolean(raw)}
            onChange={(e) => commit(e.target.checked ? "true" : "false")}
            onBlur={() => setTouched(true)}
          />
          {labelRow}
        </span>
        {help}
      </label>
    );
  }
  return (
    <label className="block text-sm text-slate-300">
      {labelRow}
      <span className="mt-1 flex items-center gap-2">
        <input
          className={className}
          type={ui.widget === "number" ? "number" : "text"}
          value={input}
          required={isRequired}
          placeholder={placeholder}
          onChange={(e) => commit(e.target.value)}
          onBlur={onBlur}
        />
        {rightLabel ? (
          <span className="shrink-0 text-xs text-slate-400">{rightLabel}</span>
        ) : null}
        {action}
      </span>
      {help}
    </label>
  );
}
