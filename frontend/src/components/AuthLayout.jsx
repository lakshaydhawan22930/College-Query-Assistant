// Two-column layout for Login and Sign up: brand panel on the left, the form on the right.
import Icon from "./Icon.jsx";

const POINTS = [
  "Find the right professor for your subject and language",
  "Request a session in their free time slots",
  "Get approved, consult, and leave a review",
];

export default function AuthLayout({ children }) {
  return (
    <div className="auth">
      <aside className="auth-aside">
        <h2>Get help from the right professor, faster.</h2>
        <p>College Query Assistant connects students with professors for exam prep and tricky topics.</p>
        <ul className="auth-points">
          {POINTS.map((point) => (
            <li key={point}><span className="tick"><Icon name="check" size={13} /></span>{point}</li>
          ))}
        </ul>
      </aside>
      <main className="auth-main">
        <div className="auth-card">{children}</div>
      </main>
    </div>
  );
}
