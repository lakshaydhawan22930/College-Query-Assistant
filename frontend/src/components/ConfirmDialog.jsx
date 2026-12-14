// Centred "Are you sure?" pop-up with a safe button (e.g. Cancel / Wait) and a red Yes button.
import { useEffect, useRef } from "react";
import Icon from "./Icon.jsx";

// confirm = { title, message, yesLabel, noLabel } to show it, or null to hide it
export default function ConfirmDialog({ confirm, onYes, onCancel }) {
  const cancelRef = useRef(null);

  // Cancel is focused first (the safe choice), and Escape cancels
  useEffect(() => {
    if (!confirm) return;
    cancelRef.current?.focus();
    const cancelOnEscape = (event) => event.key === "Escape" && onCancel();
    document.addEventListener("keydown", cancelOnEscape);
    return () => document.removeEventListener("keydown", cancelOnEscape);
  }, [confirm]);

  if (!confirm) return null;

  return (
    <div className="popup-backdrop" onClick={onCancel}>
      <div className="popup" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title"
           onClick={(event) => event.stopPropagation()}>
        <div className="popup-icon popup-icon-danger"><Icon name="alert" size={30} /></div>
        <h2 id="confirm-title">{confirm.title}</h2>
        <p className="muted">{confirm.message}</p>
        <div className="popup-actions">
          <button ref={cancelRef} className="btn btn-secondary" onClick={onCancel}>{confirm.noLabel ?? "Cancel"}</button>
          <button className="btn btn-danger" onClick={onYes}>{confirm.yesLabel ?? "Yes"}</button>
        </div>
      </div>
    </div>
  );
}
