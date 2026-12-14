// Login page: students and professors (F2), or with `admin` set, the separate admin login (F16).
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { adminLogin, login } from "../api.js";
import { homePathFor, useAuth } from "../auth.jsx";
import AuthLayout from "../components/AuthLayout.jsx";
import FormError from "../components/FormError.jsx";

export default function Login({ admin = false }) {
  const { user, logIn } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={homePathFor(user)} replace />;

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await (admin ? adminLogin : login)(username.trim(), password);
      logIn(result);
      navigate(homePathFor(result.user));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthLayout>
      <h1>{admin ? "Admin login" : "Welcome back"}</h1>
      <p className="subtitle">{admin ? "For the college admin, to manage professors." : "Log in as a student or professor."}</p>
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field-label">Username</span>
          <input className="input" value={username} onChange={(e) => setUsername(e.target.value)}
                 placeholder={admin ? "Admin username" : "e.g. ghei_anu"} autoComplete="username" autoFocus required />
        </label>
        <label className="field">
          <span className="field-label">Password</span>
          <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                 placeholder="Your password" autoComplete="current-password" required />
        </label>
        <FormError message={error} />
        <button type="submit" className="btn btn-primary btn-block btn-lg" disabled={busy}>
          {busy ? "Logging in…" : "Log in"}
        </button>
      </form>
      {admin ? (
        <p className="auth-switch">Student or professor? <Link to="/login">Log in here</Link></p>
      ) : (
        <>
          <p className="auth-switch">New student? <Link to="/signup">Create an account</Link></p>
          <p className="auth-switch admin-link">Admin? <Link to="/admin/login">Log in here</Link></p>
        </>
      )}
    </AuthLayout>
  );
}
