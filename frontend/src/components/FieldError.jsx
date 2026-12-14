// Short message under one form field: red for an error, amber (with `warning`) for a heads-up; nothing if empty.

export default function FieldError({ message, warning = false }) {
  if (!message) return null;
  return <span className={warning ? "field-warning" : "field-error"} role="alert">{warning && "⚠️ "}{message}</span>;
}
