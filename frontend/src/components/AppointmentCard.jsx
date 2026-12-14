// One appointment as a card (used by both students and professors); the buttons come in as `children`.
import { formatDate, formatTime } from "../schedule.js";
import Icon from "./Icon.jsx";

const STATUS_LABELS = {
  pending: "Pending",
  approved: "Approved",
  rejected: "Rejected",
  completed: "Completed",
  cancelled: "Cancelled",
};

export function StatusBadge({ status }) {
  return <span className={`status status-${status}`}>{STATUS_LABELS[status]}</span>;
}

export default function AppointmentCard({ appointment, viewer, children }) {
  const otherPerson = viewer === "student"
    ? `${appointment.professor_name} · ${appointment.professor_department}`
    : appointment.student_name;

  return (
    <article className="card appt-card">
      <div className="appt-when">
        <span className="appt-date">{formatDate(appointment.requested_date)}</span>
        <span className="appt-time">
          {formatTime(appointment.start_time)} – {formatTime(appointment.end_time)}
        </span>
      </div>

      <div className="appt-body">
        <div className="appt-head">
          <h3>{appointment.subject}: {appointment.topic}</h3>
          <StatusBadge status={appointment.status} />
        </div>
        <p className="muted small appt-meta">
          <Icon name="user" size={14} /> {otherPerson}
        </p>
        {appointment.description && <p className="appt-desc">“{appointment.description}”</p>}
        {appointment.professor_note && (
          <p className="appt-note"><strong>Professor's note:</strong> {appointment.professor_note}</p>
        )}
        {children && <div className="appt-actions">{children}</div>}
      </div>
    </article>
  );
}
