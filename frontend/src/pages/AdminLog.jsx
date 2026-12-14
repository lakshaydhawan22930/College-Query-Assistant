// Admin's Log history (F22): every appointment step and report, newest first, with date and time.
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { adminLog } from "../api.js";
import FormError from "../components/FormError.jsx";
import Icon from "../components/Icon.jsx";
import PageLayout from "../components/PageLayout.jsx";
import Tabs from "../components/Tabs.jsx";
import { formatDate } from "../schedule.js";

// What each kind of entry is called, and which badge colour it uses (the status-* styles)
const KINDS = {
  requested: ["Requested", "status-pending"],
  approved: ["Approved", "status-approved"],
  rejected: ["Rejected", "status-rejected"],
  completed: ["Completed", "status-completed"],
  cancelled: ["Cancelled", "status-cancelled"],
  reported: ["Reported", "status-rejected"],
  report_reviewed: ["Report reviewed", "status-off"],
};
const TABS = ["all", "appointments", "reports"];

function when(timestamp) {
  const at = new Date(timestamp);
  return {
    date: at.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" }),
    time: at.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" }),
  };
}

export default function AdminLog() {
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState(TABS.includes(searchParams.get("tab")) ? searchParams.get("tab") : "all");
  const [entries, setEntries] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setEntries(null);
    adminLog(tab === "all" ? "" : tab).then(setEntries).catch((err) => setError(err.message));
  }, [tab]);

  const tabs = [
    { key: "all", label: "All" },
    { key: "appointments", label: "Appointments" },
    { key: "reports", label: "Reports" },
  ];

  return (
    <PageLayout title="Log history" subtitle="Everything that happened, newest first: appointments and reports, with date and time.">
      <div className="toolbar"><Tabs tabs={tabs} active={tab} onChange={setTab} /></div>
      <FormError message={error} />
      {entries === null && !error && <p className="muted">Loading…</p>}

      {entries?.length === 0 && (
        <div className="card empty">
          <div className="empty-icon"><Icon name="inbox" size={26} /></div>
          <h2>Nothing yet</h2>
          <p>Appointment steps and reports will show up here as they happen.</p>
        </div>
      )}

      {entries?.length > 0 && (
        <ul className="card log-list">
          {entries.map((entry) => {
            const [label, badge] = KINDS[entry.kind] ?? [entry.kind, "status-off"];
            const at = when(entry.created_at);
            return (
              <li key={entry.id} className="log-entry">
                <div className="log-when">
                  <span className="appt-date">{at.date}</span>
                  <span className="appt-time">{at.time}</span>
                </div>
                <div className="log-body">
                  <div className="appt-head">
                    <strong>{entry.subject}: {entry.topic}</strong>
                    <span className={`status ${badge}`}>{label}</span>
                  </div>
                  <p className="muted small appt-meta">
                    <Icon name="user" size={14} /> {entry.student_name} → {entry.professor_name} · session {formatDate(entry.session_date)}
                  </p>
                  {entry.detail && (
                    <p className={entry.kind.startsWith("report") ? "report-message" : "appt-desc"}>“{entry.detail}”</p>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </PageLayout>
  );
}
