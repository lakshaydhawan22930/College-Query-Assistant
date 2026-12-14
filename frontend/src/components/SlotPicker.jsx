// A weekly slot picker: day of the week plus start and end time wheels. Used on My profile and the admin page.
import { DAYS } from "../schedule.js";
import TimeWheel, { TIMES } from "./TimeWheel.jsx";

export const NEW_SLOT = { day: 0, start: "10:00", end: "11:00" };

// The API's shape: { day: 0, start: "10:00", ... } -> { day_of_week: 0, start_time: "10:00", ... }
export function toApiSlot(slot) {
  return { day_of_week: Number(slot.day), start_time: slot.start, end_time: slot.end };
}

export default function SlotPicker({ value, onChange }) {
  // If the new start is at or after the end, move the end to one hour later so the slot stays valid
  function changeStart(start) {
    const end = value.end > start ? value.end : TIMES[TIMES.indexOf(start) + 2] ?? "23:30";
    onChange({ ...value, start, end });
  }

  return (
    <div className="slot-form-row">
      <select className="input" value={value.day} aria-label="Day"
              onChange={(e) => onChange({ ...value, day: e.target.value })}>
        {DAYS.map((day, index) => <option key={day} value={index}>{day}</option>)}
      </select>
      <TimeWheel label="Start time" value={value.start} onChange={changeStart} />
      <span className="muted">to</span>
      <TimeWheel label="End time" value={value.end} onChange={(end) => onChange({ ...value, end })} />
    </div>
  );
}
