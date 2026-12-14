// Shows a professor's weekly slots grouped by day; optional delete buttons for the professor's own page.
import { DAYS, formatTime, slotsByDay } from "../schedule.js";

export default function WeeklySchedule({ slots, onDelete, deletingId }) {
  if (slots.length === 0) {
    return <p className="muted">No time slots yet.</p>;
  }

  const groups = slotsByDay(slots);
  return (
    <ul className="schedule">
      {DAYS.map((day, index) => groups[index] && (
        <li key={day} className="schedule-day">
          <span className="schedule-day-name">{day}</span>
          <div className="schedule-slots">
            {groups[index].map((slot) => (
              <span key={slot.id} className="slot-pill">
                {formatTime(slot.start_time)} – {formatTime(slot.end_time)}
                {onDelete && (
                  <button className="slot-remove" title="Remove this slot" disabled={deletingId === slot.id}
                          onClick={() => onDelete(slot)}>×</button>
                )}
              </span>
            ))}
          </div>
        </li>
      ))}
    </ul>
  );
}
