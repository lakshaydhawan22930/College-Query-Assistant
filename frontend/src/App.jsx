// Main layout: the top bar plus which page shows at which address (and who may open it).
import { Routes, Route } from "react-router-dom";

import { useAuth } from "./auth.jsx";
import { ChatProvider } from "./chatSession.jsx";
import RequireRole from "./components/RequireRole.jsx";
import TopBar from "./components/TopBar.jsx";
import Home from "./pages/Home.jsx";
import Login from "./pages/Login.jsx";
import Signup from "./pages/Signup.jsx";
import Professors from "./pages/Professors.jsx";
import ProfessorDetail from "./pages/ProfessorDetail.jsx";
import Chatbot from "./pages/Chatbot.jsx";
import MyAppointments from "./pages/MyAppointments.jsx";
import Requests from "./pages/Requests.jsx";
import MyProfile from "./pages/MyProfile.jsx";
import Admin from "./pages/Admin.jsx";
import AdminLog from "./pages/AdminLog.jsx";

const studentOnly = (page) => <RequireRole role="student">{page}</RequireRole>;
const professorOnly = (page) => <RequireRole role="professor">{page}</RequireRole>;
const adminOnly = (page) => <RequireRole role="admin">{page}</RequireRole>;

export default function App() {
  const { user } = useAuth();
  return (
    <>
      <TopBar />
      {/* Each page sets its own width: auth pages are full-width, the others use .container */}
      {/* The chat stays while moving between pages. A new `key` on log out (or another login)
          starts a fresh, empty chat; a page refresh clears it too */}
      <ChatProvider key={user?.id ?? "logged-out"}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/professors" element={studentOnly(<Professors />)} />
          <Route path="/professors/:id" element={studentOnly(<ProfessorDetail />)} />
          <Route path="/chat" element={studentOnly(<Chatbot />)} />
          <Route path="/my-appointments" element={studentOnly(<MyAppointments />)} />
          <Route path="/requests" element={professorOnly(<Requests />)} />
          <Route path="/my-profile" element={professorOnly(<MyProfile />)} />
          <Route path="/admin/login" element={<Login key="admin" admin />} />
          <Route path="/admin" element={adminOnly(<Admin />)} />
          <Route path="/admin/log" element={adminOnly(<AdminLog />)} />
        </Routes>
      </ChatProvider>
    </>
  );
}
