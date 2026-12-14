// Request form on a professor's profile (F8): pick a slot, a date and a free 30-minute session, then describe the help needed.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { requestAppointment, takenSessions } from "../api.js";
import { DAYS, formatDate, formatTime, hasStarted, isTaken, sessionsOf, upcomingDates } from "../schedule.js";
import { contactDetailsWarning } from "../privacy.js";
import { chaptersFor, subjectsOf } from "../syllabus.js";
import FieldError from "./FieldError.jsx";
import FormError from "./FormError.jsx";

const EMPTY = { slotId: "", date: "", session: "", subject: "", topic: "", customTopic: "", description: "" };
const OTHER = "__other__"; // the "Other (type it)" choice in the Topic list

export default function BookingForm({ professor }) {
  const subjects = subjectsOf(professor);
  const [form, setForm] = useState({ ...EMPTY, slotId: professor.slots[0]?.id ?? "", subject: subjects[0] ?? "" });
  const [error, setError] = useState("");
  const [booked, setBooked] = useState(null);
  const [busy, setBusy] = useState(false);
  const [bookedTimes, setBookedTimes] = useState([]); // other students' sessions in this slot on this date

  const slot = professor.slots.find((s) => s.id === Number(form.slotId));
  const sessions = slot ? sessionsOf(slot) : [];
  // Today counts only while the slot's last session hasn't started
  const dates = slot ? upcomingDates(slot.day_of_week, sessions[sessions.length - 1].start) : [];
  const date = form.date || dates[0];
  const isFree = (session) => !isTaken(session, bookedTimes) && !hasStarted(session, date);
  const session = form.session || sessions.find(isFree)?.start || "";
  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }));

  useEffect(() => {
    if (!slot || !date) return;
    takenSessions(slot.id, date).then(setBookedTimes).catch(() => setBookedTimes([]));
  }, [slot?.id, date, booked]); // `booked` refreshes the list after a successful request
  const chapters = chaptersFor(form.subject);
  // R9: a warning as soon as contact details are typed. The button still works, so an attempt reaches the admin
  const topicError = contactDetailsWarning(form.topic === OTHER ? form.customTopic : form.topic);
  const descriptionError = contactDetailsWarning(form.description);

  function changeSubject(subject) {
    setForm((f) => ({ ...f, subject, topic: "", customTopic: "" })); // a new subject has different chapters
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const appointment = await requestAppointment({
        professor_id: professor.id,
        slot_id: Number(form.slotId),
        requested_date: date,
        start_time: session,
        subject: form.subject,
        topic: form.topic === OTHER ? form.customTopic : form.topic,
        description: form.description,
      });
      setBooked(appointment);
      setForm({ ...EMPTY, slotId: form.slotId, subject: form.subject });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!professor.is_available) {
    return <p className="muted">This professor isn't taking requests right now. Please check back later.</p>;
  }
  if (professor.slots.length === 0) {
    return <p className="muted">This professor hasn't added any time slots yet.</p>;
  }
  if (booked) {
    return (
      <div className="success-box">
        <strong>Request sent ✓</strong>
        <p>
          {formatDate(booked.requested_date)}, {formatTime(booked.start_time)} – {formatTime(booked.end_time)}.
          {" "}{professor.name} will approve or
          reject it. You can follow it in <Link to="/my-appointments">My appointments</Link>.
        </p>
        <button className="btn btn-secondary" onClick={() => setBooked(null)}>Book another session</button>
      </div>
    );
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <div className="form-row">
        <label className="field">
          <span className="field-label">Time slot</span>
          <select className="input" value={form.slotId}
                  onChange={(e) => setForm((f) => ({ ...f, slotId: e.target.value, date: "", session: "" }))}>
            {professor.slots.map((s) => (
              <option key={s.id} value={s.id}>
                {DAYS[s.day_of_week]}, {formatTime(s.start_time)} – {formatTime(s.end_time)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field-label">Date</span>
          <select className="input" value={date}
                  onChange={(e) => setForm((f) => ({ ...f, date: e.target.value, session: "" }))}>
            {dates.map((d) => <option key={d} value={d}>{formatDate(d)}</option>)}
          </select>
        </label>
      </div>

      <label className="field">
        <span className="field-label">Session (30 minutes)</span>
        <select className="input" value={session} onChange={(e) => set("session", e.target.value)}>
          {!session && <option value="">All sessions on this date are booked</option>}
          {sessions.map((s) => (
            <option key={s.start} value={s.start} disabled={!isFree(s)}
                    className={isTaken(s, bookedTimes) ? "session-booked" : ""}>
              {formatTime(s.start)} – {formatTime(s.end)}
              {isTaken(s, bookedTimes) ? " (booked)" : hasStarted(s, date) ? " (started)" : ""}
            </option>
          ))}
        </select>
      </label>

      <div className="help-with">
        <h3>I need help with</h3>
        <div className="form-row">
          <label className="field">
            <span className="field-label">Subject</span>
            <select className="input" value={form.subject} required onChange={(e) => changeSubject(e.target.value)}>
              {subjects.map((subject) => <option key={subject} value={subject}>{subject}</option>)}
            </select>
          </label>
          <label className="field">
            <span className="field-label">Topic</span>
            {chapters.length > 0 ? (
              <select className="input" value={form.topic} required onChange={(e) => set("topic", e.target.value)}>
                <option value="" disabled>Choose a chapter</option>
                {chapters.map((chapter) => <option key={chapter} value={chapter}>{chapter}</option>)}
                <option value={OTHER}>Other (type it)</option>
              </select>
            ) : (
              <input className={`input ${topicError ? "input-warning" : ""}`} value={form.topic} maxLength={150}
                     required placeholder="e.g. Recursion" onChange={(e) => set("topic", e.target.value)} />
            )}
            {form.topic !== OTHER && <FieldError warning message={topicError} />}
          </label>
        </div>

        {form.topic === OTHER && (
          <label className="field">
            <span className="field-label">Your topic</span>
            <input className={`input ${topicError ? "input-warning" : ""}`} value={form.customTopic} maxLength={150}
                   required autoFocus placeholder={`A ${form.subject} topic not in the list`}
                   onChange={(e) => set("customTopic", e.target.value)} />
            <FieldError warning message={topicError} />
          </label>
        )}
      </div>

      <label className="field">
        <span className="field-label">What do you need help with? <span className="muted">(optional)</span></span>
        <textarea className={`input ${descriptionError ? "input-warning" : ""}`} rows={3} maxLength={1000}
                  value={form.description} placeholder="A few lines so the professor can prepare"
                  onChange={(e) => set("description", e.target.value)} />
        <FieldError warning message={descriptionError} />
      </label>

      <FormError message={error} />
      <button className="btn btn-primary" disabled={busy || !session}>
        {busy ? "Sending…" : "Request appointment"}
      </button>
    </form>
  );
}
