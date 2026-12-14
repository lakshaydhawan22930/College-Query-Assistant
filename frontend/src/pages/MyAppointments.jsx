// Student's own requests (F9): status of each, cancel while pending, clear past ones, review once completed (F12).
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { cancelAppointment, clearAppointment, clearPastAppointments, myAppointments } from "../api.js";
import AppointmentCard from "../components/AppointmentCard.jsx";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import FormError from "../components/FormError.jsx";
import Icon from "../components/Icon.jsx";
import MoreMenu from "../components/MoreMenu.jsx";
import PageLayout from "../components/PageLayout.jsx";
import ReviewForm from "../components/ReviewForm.jsx";
import Tabs from "../components/Tabs.jsx";
import { formatDate, newestFirst } from "../schedule.js";

const GROUPS = {
  active: ["pending", "approved"],
  past: ["completed", "rejected", "cancelled"],
};

export default function MyAppointments() {
  const [appointments, setAppointments] = useState(null);
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState(GROUPS[searchParams.get("tab")] ? searchParams.get("tab") : "active");
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [confirmCancel, setConfirmCancel] = useState(null); // the appointment whose "Cancel?" pop-up is open
  const [confirmClear, setConfirmClear] = useState(null); // an appointment, or "all", whose "Clear?" pop-up is open
  const [reviewingId, setReviewingId] = useState(null); // the appointment whose review form is open

  useEffect(() => {
    myAppointments().then(setAppointments).catch((err) => setError(err.message));
  }, []);

  async function cancel(appointment) {
    setConfirmCancel(null);
    setBusyId(appointment.id);
    setError("");
    try {
      const updated = await cancelAppointment(appointment.id);
      setAppointments((list) => list.map((a) => (a.id === updated.id ? updated : a)));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  // F9: hide one past appointment, or all of them, from this list (the professor still has them)
  async function clear(target) {
    setConfirmClear(null);
    setError("");
    try {
      if (target === "all") {
        await clearPastAppointments();
        setAppointments((list) => list.filter((a) => !GROUPS.past.includes(a.status)));
      } else {
        await clearAppointment(target.id);
        setAppointments((list) => list.filter((a) => a.id !== target.id));
      }
    } catch (err) {
      setError(err.message);
    }
  }

  function markReviewed(review) {
    setAppointments((list) => list.map((a) => (a.id === review.appointment_id ? { ...a, has_review: true } : a)));
    setReviewingId(null);
  }

  const list = appointments ?? [];
  const shown = list.filter((a) => GROUPS[tab].includes(a.status));
  if (tab === "past") shown.sort(newestFirst); // most recent first; Upcoming stays soonest first
  const tabs = [
    { key: "active", label: "Upcoming", count: list.filter((a) => GROUPS.active.includes(a.status)).length },
    { key: "past", label: "Past", count: list.filter((a) => GROUPS.past.includes(a.status)).length },
  ];

  return (
    <PageLayout title="My appointments" subtitle="Track your requests. Professors approve or reject them, then mark them completed.">
      <div className="toolbar">
        <Tabs tabs={tabs} active={tab} onChange={setTab} />
        <div className="toolbar-actions">
          {tab === "past" && shown.length > 0 && (
            <button className="btn btn-secondary" onClick={() => setConfirmClear("all")}>Clear all</button>
          )}
          <Link to="/professors" className="btn btn-primary">+ Book a session</Link>
        </div>
      </div>
      <FormError message={error} />

      {appointments === null && !error && <p className="muted">Loading…</p>}

      {appointments !== null && shown.length === 0 && (
        <div className="card empty">
          <div className="empty-icon"><Icon name="calendar" size={26} /></div>
          <h2>{tab === "active" ? "No upcoming sessions" : "Nothing here yet"}</h2>
          <p>{tab === "active" ? "Find a professor and request a session." : "Finished, rejected and cancelled requests show here."}</p>
        </div>
      )}

      <div className="appt-list">
        {shown.map((appointment) => (
          <AppointmentCard key={appointment.id} appointment={appointment} viewer="student">
            {appointment.status === "pending" && (
              <button className="btn btn-secondary" disabled={busyId === appointment.id} onClick={() => setConfirmCancel(appointment)}>
                Cancel request
              </button>
            )}
            {appointment.status === "completed" && !appointment.has_review && reviewingId !== appointment.id && (
              <button className="btn btn-secondary" onClick={() => setReviewingId(appointment.id)}>★ Leave a review</button>
            )}
            {reviewingId === appointment.id && (
              <ReviewForm appointment={appointment} onDone={markReviewed} onCancel={() => setReviewingId(null)} />
            )}
            {appointment.has_review && (
              <span className="saved">
                ✓ Reviewed. <Link to={`/professors/${appointment.professor_id}`}>See it on the profile</Link>
              </span>
            )}
            {GROUPS.past.includes(appointment.status) && reviewingId !== appointment.id && (
              <MoreMenu label="Appointment options"
                        items={[{ label: "Delete", danger: true, onClick: () => setConfirmClear(appointment) }]} />
            )}
          </AppointmentCard>
        ))}
      </div>

      <ConfirmDialog
        confirm={confirmCancel && {
          title: "Cancel this appointment?",
          message: `${confirmCancel.subject}: ${confirmCancel.topic} with ${confirmCancel.professor_name}, ` +
            `${formatDate(confirmCancel.requested_date)}. You'll need to book again if you change your mind.`,
          yesLabel: "Cancel my appointment",
          noLabel: "Wait",
        }}
        onYes={() => cancel(confirmCancel)}
        onCancel={() => setConfirmCancel(null)}
      />

      <ConfirmDialog
        confirm={confirmClear && {
          title: confirmClear === "all" ? "Clear all past appointments?" : "Delete this appointment?",
          message: (confirmClear === "all"
            ? "They'll be removed from your Past list."
            : `${confirmClear.subject}: ${confirmClear.topic} with ${confirmClear.professor_name} will be removed from your Past list.`) +
            " Your professors still have the records, and any reviews you wrote stay on their profiles." +
            (confirmClear !== "all" && confirmClear.status === "completed" && !confirmClear.has_review
              ? " You won't be able to review this session afterwards." : ""),
          yesLabel: confirmClear === "all" ? "Clear all" : "Delete",
          noLabel: "Keep",
        }}
        onYes={() => clear(confirmClear)}
        onCancel={() => setConfirmClear(null)}
      />
    </PageLayout>
  );
}
