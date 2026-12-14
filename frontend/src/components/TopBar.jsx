// Navigation bar on every page: logo, the links for the logged-in role, and the user's avatar + Log out.
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import Icon from "./Icon.jsx";
import { initials } from "./ProfessorCard.jsx";

const LINKS_BY_ROLE = {
  student: [
    ["/professors", "Book a Session"],
    ["/chat", "Ask the assistant"],
    ["/my-appointments", "My appointments"],
  ],
  professor: [
    ["/requests", "Requests"],
    ["/my-profile", "My profile"],
  ],
  admin: [
    ["/admin", "Manage professors"],
    ["/admin/log", "Log history"],
  ],
};

export default function TopBar() {
  const { user, logOut } = useAuth();
  const navigate = useNavigate();

  function handleLogOut() {
    logOut();
    navigate("/login");
  }

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <Link to="/" className="brand">
          <span className="brand-mark"><Icon name="logo" size={18} /></span>
          <span className="brand-text">College Query Assistant</span>
        </Link>

        {user ? (
          <>
            <nav className="nav">
              {LINKS_BY_ROLE[user.role].map(([path, label]) => (
                // `end`: "/admin" shouldn't also light up on "/admin/log"
                <NavLink key={path} to={path} end={path === "/admin"}>{label}</NavLink>
              ))}
            </nav>
            <div className="user-menu">
              <div className="avatar">{initials(user.full_name)}</div>
              <div>
                <div className="user-name">{user.full_name}</div>
                <div className="user-role">{user.role}</div>
              </div>
              <button className="btn btn-ghost" onClick={handleLogOut} title="Log out">
                <Icon name="logout" size={18} />
              </button>
            </div>
          </>
        ) : (
          <div className="user-menu">
            <Link to="/login" className="btn btn-ghost">Log in</Link>
            <Link to="/signup" className="btn btn-primary">Sign up</Link>
          </div>
        )}
      </div>
    </header>
  );
}
