// A professor's reviews, newest first (F13), plus the `Stars` row used to show one rating.
import { useEffect, useState } from "react";
import { listReviews } from "../api.js";
import FormError from "./FormError.jsx";
import Icon from "./Icon.jsx";

// "2026-10-27T15:04:00+05:30" -> "27 Oct 2026", in the viewer's own time zone
function formatPostedDate(timestamp) {
  return new Date(timestamp).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export function Stars({ rating, size = 15 }) {
  return (
    <span className="stars" role="img" aria-label={`${rating} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((star) => (
        <span key={star} className={star <= rating ? "on" : ""}><Icon name="star" size={size} /></span>
      ))}
    </span>
  );
}

export default function ReviewList({ professorId, emptyText = "No reviews yet." }) {
  const [reviews, setReviews] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    listReviews(professorId).then(setReviews).catch((err) => setError(err.message));
  }, [professorId]);

  if (error) return <FormError message={error} />;
  if (reviews === null) return <p className="muted small">Loading reviews…</p>;
  if (reviews.length === 0) return <p className="muted">{emptyText}</p>;

  return (
    <ul className="review-list">
      {reviews.map((review) => (
        <li key={review.id} className="review">
          <div className="review-head">
            <Stars rating={review.rating} />
            <span className="muted small">{formatPostedDate(review.created_at)}</span>
          </div>
          <p className="review-topic">{review.subject}: {review.topic}</p>
          {review.comment && <p className="review-comment">“{review.comment}”</p>}
          <p className="muted small review-author">— {review.student_name}</p>
        </li>
      ))}
    </ul>
  );
}
