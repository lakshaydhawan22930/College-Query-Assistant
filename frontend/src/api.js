// The one place where the frontend talks to the backend API.

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const TOKEN_KEY = "cqa_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

// Sends a request, adds the login token, and turns errors into readable messages.
export async function apiRequest(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    // The browser's own message here is just "Failed to fetch"
    throw new Error("Can't reach the server. Is the backend running?");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = data?.detail || `Request failed (${response.status})`;
    throw new Error(typeof message === "string" ? message : "Invalid input");
  }
  return data;
}

export function checkHealth() {
  return apiRequest("/health");
}

// --- Login (Phase 3) ---
export function login(username, password) {
  return apiRequest("/api/auth/login", { method: "POST", body: { username, password } });
}

export function signup(username, fullName, password) {
  return apiRequest("/api/auth/signup", { method: "POST", body: { username, full_name: fullName, password } });
}

export function getMe() {
  return apiRequest("/api/auth/me");
}

// --- Professors (Phase 4) ---
export function listProfessors(filters = {}) {
  // Only send filters that are actually set, e.g. { department: "Physics", available: true }
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "" && value !== null && value !== undefined && value !== false) params.set(key, value);
  }
  const query = params.toString();
  return apiRequest(`/api/professors${query ? `?${query}` : ""}`);
}

export function getProfessor(id) {
  return apiRequest(`/api/professors/${id}`);
}

export function updateMyProfile(changes) {
  return apiRequest("/api/professors/me", { method: "PUT", body: changes });
}

export function addMySlot(dayOfWeek, startTime, endTime) {
  return apiRequest("/api/professors/me/slots", {
    method: "POST",
    body: { day_of_week: dayOfWeek, start_time: startTime, end_time: endTime },
  });
}

export function deleteMySlot(slotId) {
  return apiRequest(`/api/professors/me/slots/${slotId}`, { method: "DELETE" });
}

// --- Appointments (Phase 5) ---
export function requestAppointment(details) {
  return apiRequest("/api/appointments", { method: "POST", body: details });
}

// F8: booked times in a slot on a date (times only), to grey out taken 30-minute sessions
export function takenSessions(slotId, date) {
  return apiRequest(`/api/appointments/taken?slot_id=${slotId}&date=${date}`);
}

// F9: hide past appointments from the student's own list (nothing is deleted)
export function clearAppointment(id) {
  return apiRequest(`/api/appointments/${id}/clear`, { method: "POST" });
}

export function clearPastAppointments() {
  return apiRequest("/api/appointments/clear-past", { method: "POST" });
}

export function myAppointments() {
  return apiRequest("/api/appointments/mine");
}

export function cancelAppointment(id) {
  return apiRequest(`/api/appointments/${id}/cancel`, { method: "POST" });
}

export function approveAppointment(id, note) {
  return apiRequest(`/api/appointments/${id}/approve`, { method: "POST", body: { note } });
}

export function rejectAppointment(id, note) {
  return apiRequest(`/api/appointments/${id}/reject`, { method: "POST", body: { note } });
}

export function completeAppointment(id) {
  return apiRequest(`/api/appointments/${id}/complete`, { method: "POST" });
}

// --- Reviews (Phase 6) ---
export function createReview(details) {
  return apiRequest("/api/reviews", { method: "POST", body: details });
}

export function listReviews(professorId) {
  return apiRequest(`/api/professors/${professorId}/reviews`);
}

// --- Chatbot (Phase 7) ---
export function askAssistant(message) {
  return apiRequest("/api/chat", { method: "POST", body: { message } });
}

// --- Admin (Phase 9) ---
export function adminLogin(username, password) {
  return apiRequest("/api/auth/admin-login", { method: "POST", body: { username, password } });
}

export function adminListProfessors() {
  return apiRequest("/api/admin/professors");
}

export function adminAddProfessor(details) {
  return apiRequest("/api/admin/professors", { method: "POST", body: details });
}

export function adminDeleteProfessor(id) {
  return apiRequest(`/api/admin/professors/${id}`, { method: "DELETE" });
}

export function adminResetPassword(id, password) {
  return apiRequest(`/api/admin/professors/${id}/password`, { method: "POST", body: { password } });
}

export function adminAddSlot(id, dayOfWeek, startTime, endTime) {
  return apiRequest(`/api/admin/professors/${id}/slots`, {
    method: "POST",
    body: { day_of_week: dayOfWeek, start_time: startTime, end_time: endTime },
  });
}

export function adminUpdateSlot(professorId, slotId, dayOfWeek, startTime, endTime) {
  return apiRequest(`/api/admin/professors/${professorId}/slots/${slotId}`, {
    method: "PUT",
    body: { day_of_week: dayOfWeek, start_time: startTime, end_time: endTime },
  });
}

export function adminDeleteSlot(professorId, slotId) {
  return apiRequest(`/api/admin/professors/${professorId}/slots/${slotId}`, { method: "DELETE" });
}

export function adminListReports() {
  return apiRequest("/api/admin/reports");
}

export function adminReviewReport(id) {
  return apiRequest(`/api/admin/reports/${id}/review`, { method: "POST" });
}

// group: "" (everything), "appointments" or "reports"
export function adminLog(group = "") {
  return apiRequest(`/api/admin/log${group ? `?group=${group}` : ""}`);
}
