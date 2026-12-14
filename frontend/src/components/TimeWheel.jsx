// iOS-style time picker: a button that opens a scrolling wheel of times in 30-minute steps (00:00 ... 23:30).
import { useEffect, useRef, useState } from "react";

const ROW_HEIGHT = 36; // must match .time-wheel-item height in styles.css

// ["00:00", "00:30", "01:00", ... "23:30"]
export const TIMES = Array.from({ length: 48 }, (_, i) => {
  const hours = String(Math.floor(i / 2)).padStart(2, "0");
  return `${hours}:${i % 2 ? "30" : "00"}`;
});

export default function TimeWheel({ value, onChange, label }) {
  const [open, setOpen] = useState(false);
  const boxRef = useRef(null);
  const wheelRef = useRef(null);
  const index = Math.max(0, TIMES.indexOf(value));

  // When the wheel opens, roll it straight to the current time
  useEffect(() => {
    if (open) wheelRef.current.scrollTop = index * ROW_HEIGHT;
  }, [open]);

  // Close when clicking anywhere outside the picker
  useEffect(() => {
    if (!open) return;
    const closeIfOutside = (event) => {
      if (!boxRef.current.contains(event.target)) setOpen(false);
    };
    document.addEventListener("mousedown", closeIfOutside);
    return () => document.removeEventListener("mousedown", closeIfOutside);
  }, [open]);

  // While scrolling, the row in the middle band is the chosen time
  function handleScroll() {
    const middle = Math.round(wheelRef.current.scrollTop / ROW_HEIGHT);
    const time = TIMES[Math.min(TIMES.length - 1, Math.max(0, middle))];
    if (time !== value) onChange(time);
  }

  function pick(time) {
    onChange(time);
    setOpen(false);
  }

  // Arrow keys step 30 minutes; Enter or Escape closes the wheel
  function handleKey(event) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const next = TIMES[index + (event.key === "ArrowDown" ? 1 : -1)];
      if (next) onChange(next);
      if (open && next) wheelRef.current.scrollTop = TIMES.indexOf(next) * ROW_HEIGHT;
    } else if (event.key === "Escape" || event.key === "Enter") {
      if (open) event.preventDefault();
      setOpen(false);
    }
  }

  return (
    <div className="time-picker" ref={boxRef}>
      <button type="button" className="input time-picker-button" aria-label={label} aria-expanded={open}
              onClick={() => setOpen(!open)} onKeyDown={handleKey}>
        {value}
      </button>

      {open && (
        <div className="time-wheel-pop">
          <div className="time-wheel-band" />
          <div className="time-wheel" ref={wheelRef} onScroll={handleScroll} role="listbox" aria-label={label}>
            {TIMES.map((time) => (
              <div key={time} role="option" aria-selected={time === value}
                   className={`time-wheel-item ${time === value ? "selected" : ""}`} onClick={() => pick(time)}>
                {time}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
