// Simple tab buttons with optional counts, e.g. Pending (2) | Approved (1) | Past (4).
export default function Tabs({ tabs, active, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((tab) => (
        <button key={tab.key} role="tab" aria-selected={active === tab.key}
                className={active === tab.key ? "active" : ""} onClick={() => onChange(tab.key)}>
          {tab.label} {tab.count !== undefined && <span className="tab-count">{tab.count}</span>}
        </button>
      ))}
    </div>
  );
}
