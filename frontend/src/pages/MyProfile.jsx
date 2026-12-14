// Professors edit their profile, availability and weekly schedule (F6, F7), and read their own reviews (F13).
import { useEffect, useState } from "react";
import { addMySlot, deleteMySlot, getProfessor, updateMyProfile } from "../api.js";
import { useAuth } from "../auth.jsx";
import FormError from "../components/FormError.jsx";
import PageLayout from "../components/PageLayout.jsx";
import { Rating } from "../components/ProfessorCard.jsx";
import ReviewList from "../components/ReviewList.jsx";
import SuccessPopup from "../components/SuccessPopup.jsx";
import SlotPicker, { NEW_SLOT } from "../components/SlotPicker.jsx";
import WeeklySchedule from "../components/WeeklySchedule.jsx";
import { formatSlot } from "../schedule.js";

function toForm(professor) {
  return {
    name: professor.name,
    qualification: professor.qualification,
    specialization: professor.specialization,
    department: professor.department,
    languages: professor.languages.join(", "),
  };
}

export default function MyProfile() {
  const { user, updateUser } = useAuth();
  const [professor, setProfessor] = useState(null);
  const [form, setForm] = useState(null);
  const [newSlot, setNewSlot] = useState(NEW_SLOT);
  const [popup, setPopup] = useState(null); // { title, detail } while the success pop-up shows
  const [error, setError] = useState({ load: "", profile: "", slots: "" });
  const [busy, setBusy] = useState("");

  useEffect(() => {
    getProfessor(user.professor_id)
      .then((data) => { setProfessor(data); setForm(toForm(data)); })
      .catch((err) => setError((e) => ({ ...e, load: err.message })));
  }, [user.professor_id]);

  async function saveProfile(event) {
    event.preventDefault();
    setBusy("profile");
    setError((e) => ({ ...e, profile: "" }));
    try {
      const languages = form.languages.split(",").map((l) => l.trim()).filter(Boolean);
      const updated = await updateMyProfile({ ...form, languages });
      setProfessor(updated);
      setForm(toForm(updated));
      if (updated.name !== user.full_name) updateUser({ full_name: updated.name });
      setPopup({ title: "Changes saved successfully", detail: "Students will see your updated profile." });
    } catch (err) {
      setError((e) => ({ ...e, profile: err.message }));
    } finally {
      setBusy("");
    }
  }

  async function toggleAvailability() {
    setBusy("availability");
    try {
      setProfessor(await updateMyProfile({ is_available: !professor.is_available }));
    } catch (err) {
      setError((e) => ({ ...e, profile: err.message }));
    } finally {
      setBusy("");
    }
  }

  async function addSlot(event) {
    event.preventDefault();
    setBusy("add-slot");
    setError((e) => ({ ...e, slots: "" }));
    try {
      const slot = await addMySlot(Number(newSlot.day), newSlot.start, newSlot.end);
      setProfessor((p) => ({ ...p, slots: [...p.slots, slot] }));
      setPopup({ title: "Slot added successfully", detail: formatSlot(slot) });
    } catch (err) {
      setError((e) => ({ ...e, slots: err.message }));
    } finally {
      setBusy("");
    }
  }

  async function removeSlot(slot) {
    setBusy(`slot-${slot.id}`);
    setError((e) => ({ ...e, slots: "" }));
    try {
      await deleteMySlot(slot.id);
      setProfessor((p) => ({ ...p, slots: p.slots.filter((s) => s.id !== slot.id) }));
    } catch (err) {
      setError((e) => ({ ...e, slots: err.message }));
    } finally {
      setBusy("");
    }
  }

  if (error.load) return <PageLayout title="My profile"><FormError message={error.load} /></PageLayout>;
  if (!professor) return <PageLayout title="My profile" subtitle="Loading…" />;

  return (
    <PageLayout title="My profile" subtitle="Keep your details and free time slots up to date so students can find and book you.">
      <section className="card availability-card">
        <div>
          <h2>Taking requests</h2>
          <p className="muted small">
            {professor.is_available
              ? "Students can request appointments with you."
              : "You're hidden from bookings. Students can still see your profile."}
          </p>
        </div>
        <button className={`switch ${professor.is_available ? "on" : ""}`} onClick={toggleAvailability}
                disabled={busy === "availability"} aria-pressed={professor.is_available}
                aria-label="Toggle availability">
          <span />
        </button>
      </section>

      <div className="detail-grid two-equal">
        <section className="card">
          <h2>Profile details</h2>
          <form className="form" onSubmit={saveProfile}>
            <label className="field">
              <span className="field-label">Name</span>
              <input className="input" value={form.name} maxLength={100} required
                     onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </label>
            <label className="field">
              <span className="field-label">Qualification</span>
              <input className="input" value={form.qualification} maxLength={150} required
                     onChange={(e) => setForm({ ...form, qualification: e.target.value })} />
            </label>
            <label className="field">
              <span className="field-label">Area of specialization</span>
              <input className="input" value={form.specialization} maxLength={200} required
                     onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
              <span className="field-hint">Separate topics with commas, e.g. Java, C++, OOPS</span>
            </label>
            <label className="field">
              <span className="field-label">Department</span>
              <input className="input" value={form.department} maxLength={100} required
                     onChange={(e) => setForm({ ...form, department: e.target.value })} />
            </label>
            <label className="field">
              <span className="field-label">Languages</span>
              <input className="input" value={form.languages} required
                     onChange={(e) => setForm({ ...form, languages: e.target.value })} />
              <span className="field-hint">Separate with commas, e.g. English, Hindi</span>
            </label>
            <FormError message={error.profile} />
            <div className="form-actions">
              <button className="btn btn-primary" disabled={busy === "profile"}>
                {busy === "profile" ? "Saving…" : "Save changes"}
              </button>
            </div>
          </form>
        </section>

        <section className="card">
          <h2>Weekly schedule</h2>
          <p className="muted small">Students can only book these times.</p>
          <WeeklySchedule slots={professor.slots} onDelete={removeSlot} deletingId={Number(busy.replace("slot-", ""))} />

          <form className="slot-form" onSubmit={addSlot}>
            <h3>Add a slot</h3>
            <SlotPicker value={newSlot} onChange={setNewSlot} />
            <FormError message={error.slots} />
            <div className="form-actions">
              <button className="btn btn-secondary" disabled={busy === "add-slot"}>+ Add slot</button>
            </div>
          </form>
        </section>
      </div>

      <section className="card my-reviews">
        <div className="section-head">
          <h2>What students say</h2>
          <Rating average={professor.average_rating} count={professor.review_count} />
        </div>
        <ReviewList professorId={professor.id}
                    emptyText="No reviews yet. Students can review a session after you mark it completed." />
      </section>

      <SuccessPopup popup={popup} onClose={() => setPopup(null)} />
    </PageLayout>
  );
}
