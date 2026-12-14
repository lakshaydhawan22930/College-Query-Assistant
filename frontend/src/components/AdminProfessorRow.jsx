// One professor on the admin page (F18-F20): view details (incl. see/add/edit/remove slots), reset password, delete.
import { useState } from "react";
import {
  adminAddSlot, adminDeleteProfessor, adminDeleteSlot, adminResetPassword, adminUpdateSlot,
} from "../api.js";
import { formatSlot } from "../schedule.js";
import ConfirmDialog from "./ConfirmDialog.jsx";
import FormError from "./FormError.jsx";
import { AvailabilityBadge } from "./ProfessorCard.jsx";
import SlotPicker, { NEW_SLOT } from "./SlotPicker.jsx";

const byDayAndTime = (a, b) => a.day_of_week - b.day_of_week || a.start_time.localeCompare(b.start_time);

// A saved slot as the picker's value: { day_of_week: 0, start_time: "10:00:00", ... } -> { day: 0, start: "10:00", ... }
const toPickerValue = (slot) => ({ day: slot.day_of_week, start: slot.start_time.slice(0, 5), end: slot.end_time.slice(0, 5) });

// The professor's current slots, each with Edit and Remove
function SlotList({ professor, onChanged, onDone }) {
  const [editingId, setEditingId] = useState(null);
  const [draft, setDraft] = useState(NEW_SLOT);
  const [confirm, setConfirm] = useState(null); // the "Remove this slot?" pop-up
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const slots = [...professor.slots].sort(byDayAndTime);

  function startEditing(slot) {
    setEditingId(slot.id);
    setDraft(toPickerValue(slot));
    setError("");
  }

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      setEditingId(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const save = (slot) => run(async () => {
    const updated = await adminUpdateSlot(professor.id, slot.id, Number(draft.day), draft.start, draft.end);
    onChanged({ ...professor, slots: professor.slots.map((s) => (s.id === slot.id ? updated : s)) });
    onDone({ title: "Slot updated", detail: `${professor.name}: ${formatSlot(updated)}` });
  });

  const askToRemove = (slot) => setConfirm({
    slot,
    title: "Remove this slot?",
    message: `${professor.name}: ${formatSlot(slot)}. Students won't be able to book this time any more.`,
    yesLabel: "Yes, remove",
  });

  const remove = (slot) => {
    setConfirm(null);
    run(async () => {
      await adminDeleteSlot(professor.id, slot.id);
      onChanged({ ...professor, slots: professor.slots.filter((s) => s.id !== slot.id) });
      onDone({ title: "Slot removed", detail: `${professor.name}: ${formatSlot(slot)}` });
    });
  };

  if (slots.length === 0) return <p className="muted small">No time slots yet, so students can't book them.</p>;

  return (
    <>
      <ul className="admin-slots">
        {slots.map((slot) => (
          <li key={slot.id}>
            {editingId === slot.id ? (
              <div className="admin-slot-edit">
                <SlotPicker value={draft} onChange={setDraft} />
                <div className="form-actions">
                  <button className="btn btn-primary" onClick={() => save(slot)} disabled={busy}>Save</button>
                  <button className="btn btn-ghost" onClick={() => setEditingId(null)}>Cancel</button>
                </div>
              </div>
            ) : (
              <>
                <span className="slot-pill">{formatSlot(slot)}</span>
                <button className="btn btn-ghost btn-small" onClick={() => startEditing(slot)} disabled={busy}>Edit</button>
                <button className="btn btn-ghost btn-small danger-text" onClick={() => askToRemove(slot)} disabled={busy}>Remove</button>
              </>
            )}
          </li>
        ))}
      </ul>
      <FormError message={error} />
      <ConfirmDialog confirm={confirm} onYes={() => remove(confirm.slot)} onCancel={() => setConfirm(null)} />
    </>
  );
}

function Details({ professor }) {
  return (
    <dl className="facts admin-facts">
      <dt>Username</dt><dd>@{professor.username}</dd>
      <dt>Qualification</dt><dd>{professor.qualification}</dd>
      <dt>Specialization</dt><dd>{professor.specialization}</dd>
      <dt>Department</dt><dd>{professor.department}</dd>
      <dt>Languages</dt><dd>{professor.languages.join(", ")}</dd>
      <dt>Taking requests</dt><dd>{professor.is_available ? "Yes" : "No"}</dd>
    </dl>
  );
}

export default function AdminProfessorRow({ professor, onChanged, onDeleted, onDone }) {
  const [open, setOpen] = useState(""); // "", "details" or "password" (one panel at a time)
  const [newSlot, setNewSlot] = useState(NEW_SLOT);
  const [password, setPassword] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false); // the "Delete ...?" pop-up
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const wrongLogin = professor.login_role !== "professor";
  const slotCount = professor.slots.length;

  function show(panel) {
    setOpen(open === panel ? "" : panel);
    setError("");
  }

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  const addSlot = () => run(async () => {
    const saved = await adminAddSlot(professor.id, Number(newSlot.day), newSlot.start, newSlot.end);
    onChanged({ ...professor, slots: [...professor.slots, saved] });
    onDone({ title: "Slot added", detail: `${professor.name}: ${formatSlot(saved)}` });
  });

  async function resetPassword(event) {
    event.preventDefault();
    const done = await run(async () => {
      await adminResetPassword(professor.id, password);
      onDone({ title: "Password reset", detail: `Tell ${professor.name} their new password.` });
    });
    if (done) {
      setPassword("");
      setOpen("");
    }
  }

  function remove() {
    setConfirmDelete(false);
    run(async () => {
      await adminDeleteProfessor(professor.id);
      onDeleted(professor.id);
      onDone({ title: "Professor deleted", detail: `${professor.name} has been removed.` });
    });
  }

  return (
    <li className="admin-row">
      <div className="admin-row-head">
        <div>
          <strong>{professor.name}</strong>
          <span className="muted small"> · @{professor.username} · {professor.department}</span>
          <div className="muted small">
            {slotCount} slot{slotCount === 1 ? "" : "s"} · {professor.specialization}
          </div>
        </div>
        <AvailabilityBadge available={professor.is_available} />
      </div>

      {wrongLogin && (
        <p className="admin-warning">
          ⚠️ This profile is linked to a {professor.login_role} login (@{professor.username}) by mistake, so the
          professor can't log in. Delete it (the {professor.login_role}'s account is kept) and add the professor again.
        </p>
      )}

      <div className="appt-actions">
        <button className={`btn btn-secondary ${open === "details" ? "active" : ""}`} onClick={() => show("details")}
                aria-expanded={open === "details"}>
          {open === "details" ? "Hide Info" : "View Info"}
        </button>
        {!wrongLogin && (
          <button className={`btn btn-secondary ${open === "password" ? "active" : ""}`} onClick={() => show("password")}>
            Reset password
          </button>
        )}
        <button className="btn btn-danger-outline" onClick={() => setConfirmDelete(true)} disabled={busy}>Delete</button>
      </div>

      {open === "details" && (
        <div className="admin-action">
          <Details professor={professor} />
          <h4>Weekly slots</h4>
          <SlotList professor={professor} onChanged={onChanged} onDone={onDone} />
          <h4>Add a slot</h4>
          <SlotPicker value={newSlot} onChange={setNewSlot} />
          <div className="form-actions">
            <button className="btn btn-primary" onClick={addSlot} disabled={busy}>Add slot</button>
            <button className="btn btn-ghost" onClick={() => show("details")}>Hide Info</button>
          </div>
        </div>
      )}

      {open === "password" && (
        <form className="admin-action form-actions" onSubmit={resetPassword}>
          <input className="input" type="password" value={password} minLength={8} maxLength={72} required
                 placeholder="New password (8+ characters)" autoComplete="new-password"
                 onChange={(e) => setPassword(e.target.value)} />
          <button className="btn btn-primary" disabled={busy}>Save</button>
          <button type="button" className="btn btn-ghost" onClick={() => show("password")}>Cancel</button>
        </form>
      )}
      <FormError message={error} />
      <ConfirmDialog
        confirm={confirmDelete && {
          title: `Delete ${professor.name}?`,
          message: "Are you sure you want to delete this professor? This also deletes their login, all their time " +
            "slots, appointments and reviews. It can't be undone.",
          yesLabel: "Yes, delete",
        }}
        onYes={remove}
        onCancel={() => setConfirmDelete(false)}
      />
    </li>
  );
}
