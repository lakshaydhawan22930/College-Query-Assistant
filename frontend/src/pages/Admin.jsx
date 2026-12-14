// Admin page (F17-F21): reports, then add professors with their login and first slots and manage each one.
import { useEffect, useState } from "react";
import { adminAddProfessor, adminListProfessors } from "../api.js";
import AdminProfessorRow from "../components/AdminProfessorRow.jsx";
import AdminReports from "../components/AdminReports.jsx";
import FormError from "../components/FormError.jsx";
import PageLayout from "../components/PageLayout.jsx";
import SlotPicker, { NEW_SLOT, toApiSlot } from "../components/SlotPicker.jsx";
import SuccessPopup from "../components/SuccessPopup.jsx";

const EMPTY_FORM = {
  name: "", username: "", password: "", qualification: "", specialization: "", department: "",
  languages: "English", is_available: true, slots: [],
};

function byName(a, b) {
  return a.name.localeCompare(b.name);
}

export default function Admin() {
  const [professors, setProfessors] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState({ load: "", add: "" });
  const [busy, setBusy] = useState(false);
  const [popup, setPopup] = useState(null);

  useEffect(() => {
    adminListProfessors().then(setProfessors).catch((err) => setError((e) => ({ ...e, load: err.message })));
  }, []);

  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }));
  const setSlotAt = (index, slot) => set("slots", form.slots.map((s, i) => (i === index ? slot : s)));

  async function addProfessor(event) {
    event.preventDefault();
    setBusy(true);
    setError((e) => ({ ...e, add: "" }));
    try {
      const added = await adminAddProfessor({
        ...form,
        languages: form.languages.split(",").map((l) => l.trim()).filter(Boolean),
        slots: form.slots.map(toApiSlot),
      });
      setProfessors((list) => [...list, added].sort(byName));
      setForm(EMPTY_FORM);
      setPopup({ title: "Professor added", detail: `${added.name} can now log in as @${added.username}.` });
    } catch (err) {
      setError((e) => ({ ...e, add: err.message }));
    } finally {
      setBusy(false);
    }
  }

  const replaceProfessor = (updated) => setProfessors((list) => list.map((p) => (p.id === updated.id ? updated : p)));
  const dropProfessor = (id) => setProfessors((list) => list.filter((p) => p.id !== id));

  return (
    <PageLayout title="Manage professors" subtitle="Add professors with their login and time slots, reset passwords, or remove them.">
      <AdminReports />

      <div className="admin-grid">
        <section className="card">
          <h2>Professors {professors && <span className="muted small">({professors.length})</span>}</h2>
          <FormError message={error.load} />
          {professors === null && !error.load && <p className="muted">Loading…</p>}
          {professors?.length === 0 && <p className="muted">No professors yet. Add the first one with the form.</p>}
          <ul className="admin-list">
            {professors?.map((professor) => (
              <AdminProfessorRow key={professor.id} professor={professor} onChanged={replaceProfessor}
                            onDeleted={dropProfessor} onDone={setPopup} />
            ))}
          </ul>
        </section>

        <section className="card">
          <h2>Add a professor</h2>
          <form className="form" onSubmit={addProfessor}>
            <label className="field">
              <span className="field-label">Name</span>
              <input className="input" value={form.name} maxLength={100} required placeholder="e.g. Dr. Lakshay Dhawan"
                     onChange={(e) => set("name", e.target.value)} />
            </label>
            <div className="form-row">
              <label className="field">
                <span className="field-label">Username</span>
                <input className="input" value={form.username} required pattern="[A-Za-z0-9_]{3,30}"
                       title="3-30 letters, digits or _" placeholder="e.g. dhawan_lakshay" autoComplete="off"
                       onChange={(e) => set("username", e.target.value)} />
              </label>
              <label className="field">
                <span className="field-label">Starting password</span>
                <input className="input" type="password" value={form.password} minLength={8} maxLength={72} required
                       placeholder="8+ characters" autoComplete="new-password"
                       onChange={(e) => set("password", e.target.value)} />
              </label>
            </div>
            <label className="field">
              <span className="field-label">Qualification</span>
              <input className="input" value={form.qualification} maxLength={150} required
                     placeholder="e.g. PhD in XYZ" onChange={(e) => set("qualification", e.target.value)} />
            </label>
            <label className="field">
              <span className="field-label">Area of specialization</span>
              <input className="input" value={form.specialization} maxLength={200} required
                     placeholder="e.g. SQL, Excel, PostgreSQL" onChange={(e) => set("specialization", e.target.value)} />
              <span className="field-hint">Separate subjects with commas. They become the Subject choices when booking</span>
            </label>
            <div className="form-row">
              <label className="field">
                <span className="field-label">Department</span>
                <input className="input" value={form.department} maxLength={100} required
                       placeholder="e.g. Data Science" onChange={(e) => set("department", e.target.value)} />
              </label>
              <label className="field">
                <span className="field-label">Languages</span>
                <input className="input" value={form.languages} required
                       onChange={(e) => set("languages", e.target.value)} />
                <span className="field-hint">Separate with commas</span>
              </label>
            </div>
            <label className="check">
              <input type="checkbox" checked={form.is_available} onChange={(e) => set("is_available", e.target.checked)} />
              Taking requests (students can book)
            </label>

            <div className="field">
              <span className="field-label">First time slots <span className="muted">(optional)</span></span>
              {form.slots.map((slot, index) => (
                <div key={index} className="admin-slot">
                  <SlotPicker value={slot} onChange={(s) => setSlotAt(index, s)} />
                  <button type="button" className="slot-remove" aria-label="Remove slot"
                          onClick={() => set("slots", form.slots.filter((_, i) => i !== index))}>×</button>
                </div>
              ))}
              <button type="button" className="btn btn-secondary" onClick={() => set("slots", [...form.slots, NEW_SLOT])}>
                + Add a slot
              </button>
            </div>

            <FormError message={error.add} />
            <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "Adding…" : "Add professor"}</button>
          </form>
        </section>
      </div>

      <SuccessPopup popup={popup} onClose={() => setPopup(null)} />
    </PageLayout>
  );
}
