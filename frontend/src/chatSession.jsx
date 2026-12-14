// Keeps the chatbot conversation while the student moves between pages (F14).
// It lives only in memory: gone on log out or page refresh, and never saved in the browser or the database.
import { createContext, useContext, useState } from "react";

const ChatContext = createContext(null);

export function ChatProvider({ children }) {
  const [turns, setTurns] = useState([]); // the student's questions and the assistant's answers
  const [draft, setDraft] = useState(""); // a half-typed message is kept too
  return <ChatContext.Provider value={{ turns, setTurns, draft, setDraft }}>{children}</ChatContext.Provider>;
}

export function useChatSession() {
  return useContext(ChatContext);
}
