import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Clock3, Eye, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { deleteJobV2, getHistoryV2 } from "../api/v2Service";
import WorkspaceShell from "./WorkspaceShell";

function HistoryPage() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  const loadHistory = async () => {
    try {
      const data = await getHistoryV2();
      setItems(data);
      setError("");
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleDelete = async (taskId) => {
    await deleteJobV2(taskId);
    await loadHistory();
  };

  return (
    <WorkspaceShell
      currentView="history"
      currentTask={null}
      onNavigate={(view) => {
        if (view === "history") navigate("/workspace/history");
        if (view === "upload") navigate("/workspace/upload");
      }}
      onBackToUpload={() => navigate("/workspace/upload")}
      onBackToProcessing={() => {}}
    >
      <div className="mx-auto max-w-5xl">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
        >
          <h2 className="font-display text-3xl font-bold text-ink-900">Job History</h2>
          <p className="mt-3 text-ink-600">Review completed, failed, and in-progress transcript-first reports.</p>

          {error && <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 p-4 text-red-800">{error}</div>}

          <div className="mt-8 space-y-4">
            {items.map((item) => (
              <div
                key={item.task_id}
                className="flex items-center justify-between rounded-2xl border border-black/5 bg-sand-100/70 p-5"
              >
                <div>
                  <div className="font-semibold text-ink-900">{item.filename}</div>
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-ink-600">
                    <span className="inline-flex items-center gap-2">
                      <Clock3 className="h-4 w-4" />
                      {item.created_at ? new Date(item.created_at).toLocaleString() : "Unknown"}
                    </span>
                    <span className="rounded-full bg-white px-3 py-1 font-medium text-ink-700">
                      {item.status}
                    </span>
                  </div>
                  {item.error && <div className="mt-2 text-sm text-red-700">{item.error}</div>}
                </div>

                <div className="flex items-center gap-3">
                  <button
                    onClick={() => navigate(`/workspace/reports/${item.task_id}`)}
                    className="rounded-2xl bg-white p-3 text-primary-700 shadow-soft"
                  >
                    <Eye className="h-5 w-5" />
                  </button>
                  <button
                    onClick={() => handleDelete(item.task_id)}
                    className="rounded-2xl bg-white p-3 text-red-700 shadow-soft"
                  >
                    <Trash2 className="h-5 w-5" />
                  </button>
                </div>
              </div>
            ))}

            {!items.length && !error && (
              <div className="rounded-2xl bg-sand-100 p-6 text-center text-ink-600">No jobs yet.</div>
            )}
          </div>
        </motion.div>
      </div>
    </WorkspaceShell>
  );
}

export default HistoryPage;
