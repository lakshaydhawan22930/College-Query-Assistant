// One professor's full profile, weekly schedule, the request form and their reviews (F5, F8, F13).
import { useEffect, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import { getProfessor } from "../api.js";
import FormError from "../components/FormError.jsx";
import PageLayout from "../components/PageLayout.jsx";
import { AvailabilityBadge, Rating, initials } from "../components/ProfessorCard.jsx";
import BookingForm from "../components/BookingForm.jsx";
import ReviewList from "../components/ReviewList.jsx";
import WeeklySchedule from "../components/WeeklySchedule.jsx";

export default function ProfessorDetail() {
  const { id } = useParams();
  const [professor, setProfessor] = useState(null);
  const [error, setError] = useState("");

  const { hash } = useLocation();

  useEffect(() => {
    getProfessor(id).then(setProfessor).catch((err) => setError(err.message));
  }, [id]);

  // "Book" buttons (e.g. from the chatbot) link to /professors/3#book: scroll to the request form once it's shown
  useEffect(() => {
    if (professor && hash === "#book") document.getElementById("book")?.scrollIntoView({ behavior: "smooth" });
  }, [professor, hash]);

  if (error) {
    return (
      <PageLayout title="Professor" back={{ to: "/professors", label: "All professors" }}>
        <FormError message={error} />
      </PageLayout>
    );
  }
  if (!professor) return <PageLayout title="Loading…" />;

  const topics = professor.specialization.split(",").map((t) => t.trim()).filter(Boolean);

  return (
    <PageLayout title={professor.name} subtitle={`${professor.department} · ${professor.qualification}`}
                back={{ to: "/professors", label: "All professors" }}>
      <div className="detail-grid">
        <section className="card profile-card">
          <div className="avatar avatar-xl">{initials(professor.name)}</div>
          <h2>{professor.name}</h2>
          <p className="muted">{professor.qualification}</p>
          <AvailabilityBadge available={professor.is_available} />
          <dl className="facts">
            <dt>Department</dt><dd>{professor.department}</dd>
            <dt>Languages</dt><dd>{professor.languages.join(", ")}</dd>
            <dt>Rating</dt><dd><Rating average={professor.average_rating} count={professor.review_count} /></dd>
          </dl>
        </section>

        <div className="detail-main">
          <section className="card">
            <h2>Area of specialization</h2>
            <div className="chips">{topics.map((topic) => <span key={topic} className="chip">{topic}</span>)}</div>
          </section>

          <section className="card">
            <h2>Weekly schedule</h2>
            <p className="muted small">Times when {professor.name} is free for consultations.</p>
            <WeeklySchedule slots={professor.slots} />
          </section>

          <section className="card" id="book">
            <h2>Request a session</h2>
            <p className="muted small">Pick a time slot and date. {professor.name} will approve or reject your request.</p>
            <BookingForm professor={professor} />
          </section>

          <section className="card">
            <div className="section-head">
              <h2>Reviews</h2>
              <Rating average={professor.average_rating} count={professor.review_count} />
            </div>
            <ReviewList professorId={professor.id} emptyText="No reviews yet. Students can review after a completed session." />
          </section>
        </div>
      </div>
    </PageLayout>
  );
}
