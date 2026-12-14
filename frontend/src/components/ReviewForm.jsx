// Review form for a completed appointment (F12): 1–5 stars, subject and topic (pre-filled), optional comment.
import { useState } from "react";
import { createReview } from "../api.js";
import { contactDetailsWarning } from "../privacy.js";
import FieldError from "./FieldError.jsx";
import FormError from "./FormError.jsx";
import Icon from "./Icon.jsx";

const RATING_WORDS = ["", "Poor", "Fair", "Good", "Very good", "Excellent"];

function StarPicker({ value, onChange }) {
  return (
    <div className="star-picker" role="radiogroup" aria-label="Rating">
      {[1, 2, 3, 4, 5].map((star) => (
        <button type="button" key={star} role="radio" aria-checked={value === star}
                aria-label={`${star} star${star > 1 ? "s" : ""}`}
                className={star <= value ? "on" : ""} onClick={() => onChange(star)}>
          <Icon name="star" size={26} />
        </button>
      ))}
      <span className="muted small">{RATING_WORDS[value] || "Choose a rating"}</span>
    </div>
  );
}

export default function ReviewForm({ appointment, onDone, onCancel }) {
  const [form, setForm] = useState({ rating: 0, subject: appointment.subject, topic: appointment.topic, comment: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }));
  // R9: a warning as soon as contact details are typed (sending anyway is refused and reported)
  const errors = { subject: contactDetailsWarning(form.subject), topic: contactDetailsWarning(form.topic),
                   comment: contactDetailsWarning(form.comment) };

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.rating) {
      setError("Please choose a rating from 1 to 5 stars");
      return;
    }
    setError("");
    setBusy(true);
    try {
      const review = await createReview({ appointment_id: appointment.id, ...form, comment: form.comment || null });
      onDone(review);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="form review-form" onSubmit={handleSubmit}>
      <div className="field">
        <span className="field-label">How was your session with {appointment.professor_name}?</span>
        <StarPicker value={form.rating} onChange={(rating) => set("rating", rating)} />
      </div>

      <div className="form-row">
        <label className="field">
          <span className="field-label">Subject</span>
          <input className={`input ${errors.subject ? "input-warning" : ""}`} value={form.subject} maxLength={100}
                 required onChange={(e) => set("subject", e.target.value)} />
          <FieldError warning message={errors.subject} />
        </label>
        <label className="field">
          <span className="field-label">Topic</span>
          <input className={`input ${errors.topic ? "input-warning" : ""}`} value={form.topic} maxLength={150}
                 required onChange={(e) => set("topic", e.target.value)} />
          <FieldError warning message={errors.topic} />
        </label>
      </div>

      <label className="field">
        <span className="field-label">Comment <span className="muted">(optional)</span></span>
        <textarea className={`input ${errors.comment ? "input-warning" : ""}`} rows={3} maxLength={500} value={form.comment}
                  placeholder="What helped? Other students will read this."
                  onChange={(e) => set("comment", e.target.value)} />
        <FieldError warning message={errors.comment} />
        <span className="field-hint">{form.comment.length}/500</span>
      </label>

      <FormError message={error} />
      <div className="form-actions">
        <button className="btn btn-primary" disabled={busy}>{busy ? "Sending…" : "Submit review"}</button>
        <button type="button" className="btn btn-ghost" onClick={onCancel} disabled={busy}>Cancel</button>
      </div>
    </form>
  );
}
