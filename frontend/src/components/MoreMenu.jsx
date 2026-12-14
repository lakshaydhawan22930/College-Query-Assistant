// A small "⋮" button that opens a menu of actions (e.g. Delete on a past appointment); clicking outside or Escape closes it.
import { useEffect, useRef, useState } from "react";

// items = [{ label: "Delete", onClick: () => ..., danger: true }]
export default function MoreMenu({ items, label = "More options" }) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const closeOnOutsideClick = (event) => !menuRef.current?.contains(event.target) && setOpen(false);
    const closeOnEscape = (event) => event.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("mousedown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  return (
    <div className="more-menu" ref={menuRef}>
      <button type="button" className="more-menu-button" aria-label={label} aria-haspopup="menu" aria-expanded={open}
              onClick={() => setOpen((isOpen) => !isOpen)}>
        ⋮
      </button>
      {open && (
        <div className="more-menu-list" role="menu">
          {items.map((item) => (
            <button key={item.label} type="button" role="menuitem" className={item.danger ? "danger" : ""}
                    onClick={() => { setOpen(false); item.onClick(); }}>
              {item.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
