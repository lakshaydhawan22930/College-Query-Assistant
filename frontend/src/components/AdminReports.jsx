// Admin's Reports list (F21): refused messages (contact details or payment requests) not reviewed yet.
// Reviewed ones move to Log history.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminListReports, adminReviewReport } from "../api.js";
import FormError from "./FormError.jsx";
import Icon from "./Icon.jsx";

const REASONS = { contact_details: "Contact details", payment: "Payment request" };

function reportedAt(timestamp) {
  return new Date(timestamp).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

export default function AdminReports() {
  const [reports, setReports] = useState(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    adminListReports()
      .then((all) => setReports(all.filter((r) => !r.reviewed)))
      .catch((err) => setError(err.message));
  }, []);

  async function markReviewed(report) {
    setBusyId(report.id);
    setError("");
    try {
      await adminReviewReport(report.id);
      setReports((list) => list.filter((r) => r.id !== report.id)); // reviewed: it's now only in Log history
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  const open = reports?.length ?? 0;

  return (
    <section className="card admin-reports">
      <h2>
        <Icon name="alert" size={20} /> Reports{" "}
        {open > 0 ? <span className="status status-rejected">{open} new</span> : <span className="muted small">(none new)</span>}
      </h2>
      <p className="muted small">
        Messages that were refused: contact details (phone numbers, emails) from anyone, and payment requests in
        professors' notes. They were not sent; contact details are hidden. Reviewed reports move
        to <Link to="/admin/log?tab=reports">Log history</Link>.
      </p>
      <FormError message={error} />
      {reports === null && !error && <p className="muted">Loading…</p>}
      {reports?.length === 0 && <p className="muted">Nothing new to review. 👍</p>}

      <ul className="admin-list">
        {reports?.map((report) => (
          <li key={report.id} className="admin-row">
            <div className="admin-row-head">
              <div>
                <span className="status status-rejected">{REASONS[report.reason] ?? report.reason}</span>{" "}
                <strong>{report.written_by}</strong> <span className="muted small">({report.written_by_role})</span>
                <div className="muted small">
                  {report.context}
                  {report.written_by_role === "student" ? ` · to ${report.professor_name}` : ""}
                </div>
                <p className="report-message">“{report.message}”</p>
                <span className="muted small">Reported {reportedAt(report.created_at)}</span>
              </div>
              <button className="btn btn-secondary" onClick={() => markReviewed(report)} disabled={busyId === report.id}>
                Mark as reviewed
              </button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
