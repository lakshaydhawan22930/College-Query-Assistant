// Landing page for visitors (campus photo hero + feature cards); logged-in users go to their own start page.
import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { checkHealth } from "../api.js";
import { homePathFor, useAuth } from "../auth.jsx";
import Icon from "../components/Icon.jsx";

const FEATURES = [
  ["search", "Find the right professor", "Filter by department, subject and language, or just describe your problem to the assistant."],
  ["calendar", "Book a session", "Pick one of the professor's weekly slots. They approve or reject your request."],
  ["star", "Review afterwards", "Rate the session and topic so other students can choose well."],
];

export default function Home() {
  const { user } = useAuth();
  const [backendOk, setBackendOk] = useState(null);

  useEffect(() => {
    checkHealth()
      .then((data) => setBackendOk(data.status === "ok"))
      .catch(() => setBackendOk(false));
  }, []);

  if (user) return <Navigate to={homePathFor(user)} replace />;

  return (
    <>
      <section className="hero">
        <span className="hero-badge">For students and professors</span>
        <h1>Get help with exams and tough topics from <span>the right professor</span></h1>
        <p>Book one-to-one consultations with your college's professors in a few clicks.</p>
        <div className="hero-actions">
          <Link to="/signup" className="btn btn-primary btn-lg">Create student account</Link>
          <Link to="/login" className="btn btn-light btn-lg">Log in</Link>
        </div>
      </section>

      <div className="features-wrap">
        <section className="features">
          {FEATURES.map(([icon, title, text]) => (
            <div key={title} className="card feature">
              <div className="feature-icon"><Icon name={icon} size={22} /></div>
              <h2>{title}</h2>
              <p>{text}</p>
            </div>
          ))}
        </section>

        <div className="status-line">
          <span className={`dot ${backendOk === null ? "" : backendOk ? "ok" : "down"}`} />
          {backendOk === null ? "Checking server…" : backendOk ? "All systems running" : "Server not reachable"}
        </div>
      </div>
    </>
  );
}
