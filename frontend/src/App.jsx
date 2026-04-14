import { HashRouter as Router, Routes, Route } from "react-router-dom";
import LandingPage from "./components/LandingPage";
import EditorTestPage from "./components/EditorTestPage";
import EditorPage from "./components/EditorPage";
import UploadPage from "./pages/UploadPage";
import JobStatusPage from "./pages/JobStatusPage";
import ReportPage from "./pages/ReportPage";
import HistoryPage from "./pages/HistoryPage";

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/processing/:taskId" element={<JobStatusPage />} />
        <Route path="/report/:taskId" element={<ReportPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/workspace/upload" element={<UploadPage />} />
        <Route path="/workspace/jobs/:taskId" element={<JobStatusPage />} />
        <Route path="/workspace/reports/:taskId" element={<ReportPage />} />
        <Route path="/workspace/history" element={<HistoryPage />} />
        <Route path="/editor/:taskId" element={<EditorPage />} />
        <Route path="/editor-test" element={<EditorTestPage />} />
      </Routes>
    </Router>
  );
}

export default App;
