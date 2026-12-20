/** Field types: HTML values are strings; a type formats, validates, and sorts. */

const DEFAULT_ERRORS = {
  required: "This field is required",
  "too long": "This value is too long",
  "not a number": "Enter a number",
  "not an integer": "Enter a whole number",
  "below minimum": "Below the minimum",
  "above maximum": "Above the maximum",
  "not in list": "Pick a value from the list",
};

export class UIType {
  constructor(field = {}) {
    this.label = field.label || null;
    this.placeholder = field.placeholder || null;
    this.subText = field.subText || null;
    this.infoTitle = field.infoTitle || null;
    this.infoContent = field.infoContent || null;
    this.rightLabel = field.rightLabel || null;
    this.errors = field.errors || {};
  }
  fromInput(value) {
    return value;
  }
  toInput(value) {
    return value == null ? "" : String(value);
  }
  blurFormat(value) {
    return value;
  }
  focusFormat(value) {
    return value;
  }
  displayFormat(value) {
    return value == null ? "" : String(value);
  }
  validate(value) {
    return null;
  }
  errorMessage(code) {
    if (!code) return null;
    return this.errors[code] || DEFAULT_ERRORS[code] || code;
  }
  getPlaceholder() {
    return this.placeholder || "";
  }
  getSubText() {
    return this.subText || "";
  }
  getInfoTitle() {
    return this.infoTitle || this.label || "Help";
  }
  getInfoContent() {
    return this.infoContent || "";
  }
  getRightLabel() {
    return this.rightLabel || "";
  }
  getLabel() {
    return this.label || "";
  }
  compare(a, b) {
    const sa = this.displayFormat(a).toUpperCase();
    const sb = this.displayFormat(b).toUpperCase();
    if (sa < sb) return -1;
    if (sa > sb) return 1;
    return 0;
  }
  get widget() {
    return "text";
  }
}

export class TypeString extends UIType {
  constructor({ required = false, maxLength = null, ...rest } = {}) {
    super(rest);
    this.required = required;
    this.maxLength = maxLength;
  }
  blurFormat(value) {
    return value == null ? "" : String(value).trim();
  }
  validate(value) {
    const s = value == null ? "" : String(value).trim();
    if (this.required && !s) return "required";
    if (this.maxLength && s.length > this.maxLength) return "too long";
    return null;
  }
}

export class TypeNumber extends UIType {
  constructor({
    required = false,
    min = null,
    max = null,
    integer = true,
    ...rest
  } = {}) {
    super(rest);
    this.required = required;
    this.min = min;
    this.max = max;
    this.integer = integer;
  }
  fromInput(value) {
    if (value === "" || value == null) return null;
    const n = this.integer ? parseInt(value, 10) : Number(value);
    return Number.isFinite(n) ? n : value;
  }
  get widget() {
    return "number";
  }
  validate(value) {
    if (value === "" || value == null) return this.required ? "required" : null;
    const n = typeof value === "number" ? value : Number(value);
    if (!Number.isFinite(n)) return "not a number";
    if (this.integer && !Number.isInteger(n)) return "not an integer";
    if (this.min != null && n < this.min) return "below minimum";
    if (this.max != null && n > this.max) return "above maximum";
    return null;
  }
  errorMessage(code) {
    if (code === "below minimum" && this.min != null) {
      return this.errors[code] || `Must be at least ${this.min}`;
    }
    if (code === "above maximum" && this.max != null) {
      return this.errors[code] || `Must be at most ${this.max}`;
    }
    return super.errorMessage(code);
  }
  compare(a, b) {
    const na = Number(a);
    const nb = Number(b);
    const aBad = a == null || Number.isNaN(na);
    const bBad = b == null || Number.isNaN(nb);
    if (aBad && bBad) return 0;
    if (aBad) return -1;
    if (bBad) return 1;
    return na - nb;
  }
}

export class TypeEnum extends UIType {
  constructor(
    values,
    { required = false, includeBlank = false, emptyLabel = "—", ...rest } = {},
  ) {
    super({ includeBlank, emptyLabel, ...rest });
    const mapped = (values || []).map((v) =>
      typeof v === "string" ? { value: v, label: v } : v,
    );
    if (includeBlank && !mapped.some((v) => v.value === "")) {
      mapped.unshift({ value: "", label: emptyLabel });
    }
    this.values = mapped;
    this.required = required;
  }
  static fromValues(values, opts) {
    return new TypeEnum(values, opts);
  }
  get widget() {
    return "select";
  }
  labelFor(value) {
    const hit = this.values.find((v) => v.value === value);
    return hit ? hit.label : value == null ? "" : String(value);
  }
  displayFormat(value) {
    return this.labelFor(value);
  }
  validate(value) {
    if (value == null || value === "") return this.required ? "required" : null;
    if (!this.values.some((v) => v.value === value)) return "not in list";
    return null;
  }
}

export class TypeBoolean extends UIType {
  constructor(field = {}) {
    super(field);
  }
  fromInput(value) {
    return value === true || value === "true" || value === "on";
  }
  toInput(value) {
    return value ? "true" : "false";
  }
  get widget() {
    return "checkbox";
  }
  displayFormat(value) {
    return value ? "yes" : "no";
  }
}

export function typeFromField(field) {
  if (!field) return new TypeString();
  if (field.type === "enum") return TypeEnum.fromValues(field.values || [], field);
  if (field.type === "number") return new TypeNumber(field);
  if (field.type === "boolean") return new TypeBoolean(field);
  return new TypeString(field);
}
