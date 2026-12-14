// Students browse professors with filters: search, department, language, available only (F4).
import { useEffect, useMemo, useState } from "react";
import { listProfessors } from "../api.js";
import FormError from "../components/FormError.jsx";
import Icon from "../components/Icon.jsx";
import PageLayout from "../components/PageLayout.jsx";
import ProfessorCard from "../components/ProfessorCard.jsx";

const NO_FILTERS = { q: "", department: "", language: "", available: false };

export default function Professors() {
  const [allProfessors, setAllProfessors] = useState([]); // unfiltered, used to fill the dropdowns
  const [professors, setProfessors] = useState([]);
  const [filters, setFilters] = useState(NO_FILTERS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Load everyone once for the dropdown options
  useEffect(() => {
    listProfessors().then(setAllProfessors).catch(() => {});
  }, []);

  // Reload the list whenever a filter changes (the search box waits until you stop typing)
  useEffect(() => {
    setLoading(true);
    const timer = setTimeout(() => {
      listProfessors(filters)
        .then((data) => { setProfessors(data); setError(""); })
        .catch((err) => setError(err.message))
        .finally(() => setLoading(false));
    }, filters.q ? 300 : 0);
    return () => clearTimeout(timer);
  }, [filters]);

  const departments = useMemo(() => [...new Set(allProfessors.map((p) => p.department))].sort(), [allProfessors]);
  const languages = useMemo(() => [...new Set(allProfessors.flatMap((p) => p.languages))].sort(), [allProfessors]);
  const isFiltered = JSON.stringify(filters) !== JSON.stringify(NO_FILTERS);

  function setFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value }));
  }

  return (
    <PageLayout title="Find the right Professor" subtitle="Browse by department, subject and language, then open a profile to book.">
      <div className="card filter-bar">
        <label className="search-box">
          <Icon name="search" size={18} />
          <input className="input" placeholder="Search by name or subject, e.g. Java"
                 value={filters.q} onChange={(e) => setFilter("q", e.target.value)} />
        </label>
        <select className="input" value={filters.department} onChange={(e) => setFilter("department", e.target.value)}>
          <option value="">All departments</option>
          {departments.map((d) => <option key={d}>{d}</option>)}
        </select>
        <select className="input" value={filters.language} onChange={(e) => setFilter("language", e.target.value)}>
          <option value="">Any language</option>
          {languages.map((l) => <option key={l}>{l}</option>)}
        </select>
        <label className="check">
          <input type="checkbox" checked={filters.available} onChange={(e) => setFilter("available", e.target.checked)} />
          Available only
        </label>
      </div>

      <div className="list-meta">
        <span className="muted small">
          {loading ? "Loading…" : `${professors.length} professor${professors.length === 1 ? "" : "s"}`}
        </span>
        {isFiltered && <button className="btn btn-ghost" onClick={() => setFilters(NO_FILTERS)}>Clear filters</button>}
      </div>

      <FormError message={error} />

      {!loading && !error && professors.length === 0 ? (
        <div className="card empty">
          <div className="empty-icon"><Icon name="search" size={26} /></div>
          <h2>No professors match</h2>
          <p>Try another department or language, or clear the filters.</p>
        </div>
      ) : (
        <div className="prof-grid">
          {professors.map((professor) => <ProfessorCard key={professor.id} professor={professor} />)}
        </div>
      )}
    </PageLayout>
  );
}
