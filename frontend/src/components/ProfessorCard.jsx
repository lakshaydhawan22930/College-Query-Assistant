// One professor in the list: avatar, name, department, specialization, languages, rating and availability.
import { Link } from "react-router-dom";
import Icon from "./Icon.jsx";

export function initials(name) {
  const words = name.replace(/^(Dr|Prof)\.?\s+/i, "").split(/\s+/);
  return words.slice(0, 2).map((word) => word[0]?.toUpperCase()).join("");
}

export function Rating({ average, count }) {
  if (!count) return <span className="muted small">No reviews yet</span>;
  return (
    <span className="rating">
      <Icon name="star" size={15} /> {average.toFixed(1)} <span className="muted small">({count})</span>
    </span>
  );
}

export function AvailabilityBadge({ available }) {
  return (
    <span className={`status ${available ? "status-ok" : "status-off"}`}>
      {available ? "Available" : "Not available"}
    </span>
  );
}

export default function ProfessorCard({ professor }) {
  const topics = professor.specialization.split(",").map((topic) => topic.trim()).filter(Boolean);

  return (
    <Link to={`/professors/${professor.id}`} className="card prof-card">
      <div className="prof-card-top">
        <div className="avatar avatar-lg">{initials(professor.name)}</div>
        <div className="prof-card-title">
          <h3>{professor.name}</h3>
          <span className="muted small">{professor.department}</span>
        </div>
        <AvailabilityBadge available={professor.is_available} />
      </div>

      <p className="muted small prof-qualification">{professor.qualification}</p>

      <div className="chips">
        {topics.slice(0, 4).map((topic) => <span key={topic} className="chip">{topic}</span>)}
      </div>

      <div className="prof-card-footer">
        <span className="muted small">🗣 {professor.languages.join(", ")}</span>
        <Rating average={professor.average_rating} count={professor.review_count} />
      </div>
    </Link>
  );
}
