import { NavLink, Route, Routes } from "react-router-dom";

import ResearchList from "./pages/ResearchList";
import ResearchDetail from "./pages/ResearchDetail";
import ExportView from "./pages/ExportView";

export default function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>Reddit Research</h1>
        <nav>
          <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
            Research
          </NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<ResearchList />} />
        <Route path="/research/:id" element={<ResearchDetail />} />
        <Route path="/research/:id/export" element={<ExportView />} />
      </Routes>
    </div>
  );
}
