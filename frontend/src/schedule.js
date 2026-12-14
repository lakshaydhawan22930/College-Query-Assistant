// Helpers for showing weekly schedules: day names and friendly times ("14:00:00" -> "2:00 PM").

export const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export function formatTime(value) {
  const [hours, minutes] = value.split(":").map(Number);
  const suffix = hours >= 12 ? "PM" : "AM";
  const hour12 = hours % 12 || 12;
  return `${hour12}:${String(minutes).padStart(2, "0")} ${suffix}`;
}

export function formatSlot(slot) {
  return `${DAYS[slot.day_of_week]}, ${formatTime(slot.start_time)} – ${formatTime(slot.end_time)}`;
}

// Groups slots by day: { 0: [slot, slot], 2: [slot] }
export function slotsByDay(slots) {
  const groups = {};
  for (const slot of slots) {
    (groups[slot.day_of_week] ||= []).push(slot);
  }
  return groups;
}

// "2026-11-03" -> a local Date (new Date("2026-11-03") would be read as UTC and can shift a day)
function parseDate(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function toIso(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function formatDate(iso) {
  return parseDate(iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}

const toMinutes = (value) => { const [h, m] = value.split(":").map(Number); return h * 60 + m; };
const fromMinutes = (total) => `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}:00`;

// F8: the 30-minute sessions inside a slot, same rule as the backend:
// 10:00-11:00 -> [{start: "10:00:00", end: "10:30:00"}, {start: "10:30:00", end: "11:00:00"}].
// Leftover minutes are dropped; a slot shorter than 30 minutes is one session.
export function sessionsOf(slot) {
  const sessions = [];
  for (let start = toMinutes(slot.start_time); start + 30 <= toMinutes(slot.end_time); start += 30) {
    sessions.push({ start: fromMinutes(start), end: fromMinutes(start + 30) });
  }
  return sessions.length ? sessions : [{ start: slot.start_time, end: slot.end_time }];
}

// True if this session overlaps any booked time ({start_time, end_time} from the API)
export function isTaken(session, busy) {
  return busy.some((b) => toMinutes(session.start) < toMinutes(b.end_time) && toMinutes(session.end) > toMinutes(b.start_time));
}

// True if the date is today and the session has already started
export function hasStarted(session, isoDate) {
  const now = new Date();
  return isoDate === toIso(now) && now.getHours() * 60 + now.getMinutes() >= toMinutes(session.start);
}

// The next `count` dates that fall on a slot's weekday (0 = Monday), as "YYYY-MM-DD".
// Today is included only if `startTime` (the slot's last session) hasn't started yet.
export function upcomingDates(dayOfWeek, startTime = "00:00", count = 4) {
  const jsDay = (dayOfWeek + 1) % 7; // JavaScript counts Sunday as 0
  const now = new Date();
  const [hours, minutes] = startTime.split(":").map(Number);
  const slotStartedToday = now.getHours() * 60 + now.getMinutes() >= hours * 60 + minutes;
  const date = new Date(now);
  date.setHours(0, 0, 0, 0);
  if (date.getDay() === jsDay && slotStartedToday) date.setDate(date.getDate() + 1);
  while (date.getDay() !== jsDay) date.setDate(date.getDate() + 1);
  const dates = [];
  for (let i = 0; i < count; i++) {
    dates.push(toIso(date));
    date.setDate(date.getDate() + 7);
  }
  return dates;
}

// For the Past tabs: the most recent appointment first (by date, then start time)
export function newestFirst(a, b) {
  return b.requested_date.localeCompare(a.requested_date) || b.start_time.localeCompare(a.start_time);
}
