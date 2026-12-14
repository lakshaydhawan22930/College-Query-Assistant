// Centred "done" pop-up with a green tick that closes by itself after 2.5 seconds (or when clicked).
import { useEffect } from "react";
import Icon from "./Icon.jsx";

const SHOW_FOR_MS = 2500;

// popup = { title, detail } to show it, or null to hide it
export default function SuccessPopup({ popup, onClose }) {
  useEffect(() => {
    if (!popup) return;
    const timer = setTimeout(onClose, SHOW_FOR_MS);
    return () => clearTimeout(timer);
  }, [popup]);

  if (!popup) return null;

  return (
    <div className="popup-backdrop" onClick={onClose}>
      <div className="popup" role="status" aria-live="polite">
        <div className="popup-icon"><Icon name="check" size={30} /></div>
        <h2>{popup.title}</h2>
        {popup.detail && <p className="muted">{popup.detail}</p>}
      </div>
    </div>
  );
}
