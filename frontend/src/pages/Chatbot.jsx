// Chat page (F14, F15): the student describes what they need and gets a reply plus matching professors to book.
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { askAssistant } from "../api.js";
import FormError from "../components/FormError.jsx";
import Icon from "../components/Icon.jsx";
import PageLayout from "../components/PageLayout.jsx";
import ProfessorCard from "../components/ProfessorCard.jsx";
import { useChatSession } from "../chatSession.jsx";

const SUGGESTIONS = [
  "I'm stuck on Linux file permissions",
  "Who is free on Friday?",
  "Best rated professor for Java",
  "Someone who speaks Hindi",
];

function Suggestions({ onPick }) {
  return (
    <div className="chat-suggestions">
      {SUGGESTIONS.map((s) => (
        <button key={s} type="button" className="chip chip-button" onClick={() => onPick(s)}>{s}</button>
      ))}
    </div>
  );
}

// One answer. For a message that isn't a study question (off_topic) there are no cards, only the suggestions again
function BotTurn({ turn, onPick }) {
  return (
    <div className="chat-turn">
      <div className="chat-bubble bot">
        {turn.removed_personal_info && (
          <p className="chat-privacy-note">
            🔒 I removed an email or phone number from your message before using it. No need to share contact details here.
          </p>
        )}
        <p>{turn.reply}</p>
        {!turn.used_ai && !turn.off_topic && (
          <span className="chat-note">Simple reply: the AI assistant isn't available right now.</span>
        )}
      </div>
      {turn.off_topic && <Suggestions onPick={onPick} />}
      {turn.professors.length > 0 && (
        <div className="chat-cards">
          {turn.professors.map((professor) => (
            <div key={professor.id} className="chat-card">
              <ProfessorCard professor={professor} />
              {professor.is_available && (
                <Link to={`/professors/${professor.id}#book`} className="btn btn-primary btn-block">Book</Link>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function Chatbot() {
  // Kept while moving between pages; cleared on log out or refresh. Never saved (see chatSession.jsx)
  const { turns, setTurns, draft: message, setDraft: setMessage } = useChatSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  // Keep the newest message in view
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns, busy]);

  async function send(text) {
    const question = text.trim();
    if (!question || busy) return;
    setError("");
    setMessage("");
    setTurns((t) => [...t, { from: "student", text: question }]);
    setBusy(true);
    try {
      const answer = await askAssistant(question);
      setTurns((t) => [...t, { from: "bot", ...answer }]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handleKeyDown(event) {
    // Enter sends; Shift+Enter makes a new line
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      send(message);
    }
  }

  return (
    <PageLayout title="Ask the assistant" subtitle="Describe what you need help with and get matched to the right professors." compact wide>
      <section className="card chat">
        <div className="chat-log">
          <div className="chat-turn">
            <div className="chat-bubble bot">
              <p>Hi! Tell me what you need help with: a subject, a topic, a day you're free, or a language you prefer.</p>
            </div>
            {turns.length === 0 && <Suggestions onPick={send} />}
          </div>

          {turns.map((turn, index) => turn.from === "student"
            ? <div key={index} className="chat-bubble student">{turn.text}</div>
            : <BotTurn key={index} turn={turn} onPick={send} />)}

          {busy && <div className="chat-bubble bot chat-typing">Working...</div>}
          <div ref={endRef} />
        </div>

        <FormError message={error} />
        <form className="chat-input" onSubmit={(e) => { e.preventDefault(); send(message); }}>
          <textarea className="input" rows={1} maxLength={500} value={message} placeholder="e.g. I need help with React hooks"
                    onChange={(e) => setMessage(e.target.value)} onKeyDown={handleKeyDown} />
          <button className="btn btn-primary" disabled={busy || !message.trim()} aria-label="Send">
            <Icon name="chat" size={18} /> Send
          </button>
        </form>
        <p className="muted small chat-privacy">Don't share personal details here. Your messages aren't saved.</p>
      </section>
    </PageLayout>
  );
}
