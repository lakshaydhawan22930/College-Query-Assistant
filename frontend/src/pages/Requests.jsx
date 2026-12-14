// Professor's incoming requests (F10, F11): approve or reject with an optional note, then mark completed.
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { approveAppointment, completeAppointment, myAppointments, rejectAppointment } from "../api.js";
import AppointmentCard from "../components/AppointmentCard.jsx";
import FieldError from "../components/FieldError.jsx";
import FormError from "../components/FormError.jsx";
import Icon from "../components/Icon.jsx";
import PageLayout from "../components/PageLayout.jsx";
import Tabs from "../components/Tabs.jsx";
import { paymentWarning } from "../moderation.js";
import { contactDetailsWarning } from "../privacy.js";
import { newestFirst } from "../schedule.js";

const GROUPS = {
  pending: ["pending"],
  approved: ["approved"],
  past: ["completed", "rejected", "cancelled"],
};

const EMPTY_TEXT = {
  pending: "No new requests. They'll show up here when students book your slots.",
  approved: "No approved sessions waiting.",
  past: "Completed, rejected and cancelled requests show here.",
};

export default function Requests() {
  const [appointments, setAppointments] = useState(null);
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState(GROUPS[searchParams.get("tab")] ? searchParams.get("tab") : "pending");
  const [notes, setNotes] = useState({});
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    myAppointments().then(setAppointments).catch((err) => setError(err.message));
  }, []);

  async function act(appointment, action) {
    setBusyId(appointment.id);
    setError("");
    try {
      const note = notes[appointment.id]?.trim() || null;
      const updated = action === "approve" ? await approveAppointment(appointment.id, note)
        : action === "reject" ? await rejectAppointment(appointment.id, note)
        : await completeAppointment(appointment.id);
      setAppointments((list) => list.map((a) => (a.id === updated.id ? updated : a)));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  const list = appointments ?? [];
  const shown = list.filter((a) => GROUPS[tab].includes(a.status));
  if (tab === "past") shown.sort(newestFirst);
  const count = (key) => list.filter((a) => GROUPS[key].includes(a.status)).length;
  const tabs = [
    { key: "pending", label: "New requests", count: count("pending") },
    { key: "approved", label: "Approved", count: count("approved") },
    { key: "past", label: "Past", count: count("past") },
  ];

  return (
    <PageLayout title="Student requests" subtitle="Approve or reject requests, then mark sessions completed after you meet.">
      <div className="toolbar"><Tabs tabs={tabs} active={tab} onChange={setTab} /></div>
      <FormError message={error} />

      {appointments === null && !error && <p className="muted">Loading…</p>}

      {appointments !== null && shown.length === 0 && (
        <div className="card empty">
          <div className="empty-icon"><Icon name="inbox" size={26} /></div>
          <h2>All clear</h2>
          <p>{EMPTY_TEXT[tab]}</p>
        </div>
      )}

      <div className="appt-list">
        {shown.map((appointment) => {
          const busy = busyId === appointment.id;
          // R9 / R11: only a warning here, so trying to send it anyway still reaches the admin as a report
          const noteWarning = contactDetailsWarning(notes[appointment.id]) || paymentWarning(notes[appointment.id]);
          return (
            <AppointmentCard key={appointment.id} appointment={appointment} viewer="professor">
              {appointment.status === "pending" && (
                <>
                  <input className={`input note-input ${noteWarning ? "input-warning" : ""}`} maxLength={500}
                         placeholder="Optional note to the student" value={notes[appointment.id] ?? ""}
                         onChange={(e) => setNotes({ ...notes, [appointment.id]: e.target.value })} />
                  <button className="btn btn-success" disabled={busy}
                          onClick={() => act(appointment, "approve")}>Approve</button>
                  <button className="btn btn-danger-outline" disabled={busy}
                          onClick={() => act(appointment, "reject")}>Reject</button>
                  <FieldError warning message={noteWarning} />
                </>
              )}
              {appointment.status === "approved" && (
                <button className="btn btn-primary" disabled={busy} onClick={() => act(appointment, "complete")}>
                  Mark as completed
                </button>
              )}
            </AppointmentCard>
          );
        })}
      </div>
    </PageLayout>
  );
}
