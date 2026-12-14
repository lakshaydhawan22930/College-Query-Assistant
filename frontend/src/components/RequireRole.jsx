// Guards a page: not logged in -> go to Login; wrong role -> "not allowed" message.
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import PageLayout from "./PageLayout.jsx";

export default function RequireRole({ role, children }) {
  const { user } = useAuth();

  if (!user) return <Navigate to="/login" replace />;

  if (role && user.role !== role) {
    return (
      <PageLayout title="Not allowed">
        <section className="card empty">
          <h2>This page is only for {role}s</h2>
          <p>Use the links in the top bar to go to your own pages.</p>
        </section>
      </PageLayout>
    );
  }
  return children;
}
