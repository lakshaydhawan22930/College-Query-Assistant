// Student sign-up page (F1): creates the account and logs the student in.
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { signup } from "../api.js";
import { homePathFor, useAuth } from "../auth.jsx";
import AuthLayout from "../components/AuthLayout.jsx";
import FormError from "../components/FormError.jsx";

// "sidhant suri" -> "Sidhant Suri": only the first letter of each word changes, so "McDonald" stays as typed
function capitalizeWords(text) {
  return text.replace(/(^|\s)(\S)/g, (match, space, letter) => space + letter.toUpperCase());
}

// Letters in any language (\p{L}, plus \p{M} for accents and Hindi vowel signs), spaces, and . ' -
const VALID_NAME = /^[\p{L}\p{M}\s.'-]*$/u;
const INVALID_NAME = "Invalid name: use letters only (spaces, . ' and - are fine)";

export default function Signup() {
  const { user, logIn } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const nameError = VALID_NAME.test(fullName) ? "" : INVALID_NAME; // shown as soon as a digit or symbol is typed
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
      const result = await signup(username.trim(), fullName.trim(), password);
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
      <h1>Create your account</h1>
      <p className="subtitle">Student accounts only. Professors are added by the college.</p>
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field-label">Full name</span>
          <input className={`input ${nameError ? "input-invalid" : ""}`} value={fullName}
                 onChange={(e) => setFullName(capitalizeWords(e.target.value))} aria-invalid={Boolean(nameError)}
                 placeholder="e.g. Aman Verma" maxLength={100} autoFocus required />
          {nameError && <span className="field-error" role="alert">{nameError}</span>}
        </label>
        <label className="field">
          <span className="field-label">Username</span>
          <input className="input" value={username} onChange={(e) => setUsername(e.target.value)}
                 placeholder="e.g. aman_verma" pattern="[A-Za-z0-9_]{3,30}" autoComplete="username" required />
          <span className="field-hint">3–30 characters: letters, numbers or _</span>
        </label>
        <label className="field">
          <span className="field-label">Password</span>
          <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                 placeholder="At least 8 characters" minLength={8} autoComplete="new-password" required />
        </label>
        <FormError message={error} />
        <button type="submit" className="btn btn-primary btn-block btn-lg" disabled={busy || Boolean(nameError)}>
          {busy ? "Creating account…" : "Create account"}
        </button>
      </form>
      <p className="auth-switch">Already have an account? <Link to="/login">Log in</Link></p>
    </AuthLayout>
  );
}
