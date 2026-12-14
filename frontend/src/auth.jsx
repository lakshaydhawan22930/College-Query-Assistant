// Remembers who is logged in (user + token) and shares it with every page through useAuth().
import { createContext, useContext, useEffect, useState } from "react";
import { clearToken, getMe, getToken, saveToken } from "./api.js";

const AuthContext = createContext(null);
const USER_KEY = "cqa_user";

function loadSavedUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY));
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadSavedUser);

  function logIn(tokenResponse) {
    saveToken(tokenResponse.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(tokenResponse.user));
    setUser(tokenResponse.user);
  }

  function updateUser(changes) {
    const updated = { ...user, ...changes };
    localStorage.setItem(USER_KEY, JSON.stringify(updated));
    setUser(updated);
  }

  function logOut() {
    clearToken();
    localStorage.removeItem(USER_KEY);
    setUser(null);
  }

  // On page load: if a saved token has expired (after 8 hours), log out cleanly
  useEffect(() => {
    if (getToken()) getMe().catch(logOut);
  }, []);

  return <AuthContext.Provider value={{ user, logIn, logOut, updateUser }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}

// Where each role lands after logging in
const HOME_BY_ROLE = { student: "/professors", professor: "/requests", admin: "/admin" };

export function homePathFor(user) {
  return HOME_BY_ROLE[user?.role] ?? "/professors";
}
