import { motion } from "framer-motion";
import { Clock, History, Loader2, Upload, Video } from "lucide-react";
import { useEffect, useState } from "react";

import { getJobStatusV2 } from "../api/v2Service";

function Header({ currentView, onNavigate, onBackToUpload, currentTask, onBackToProcessing }) {
  const [taskInfo, setTaskInfo] = useState(null);

  useEffect(() => {
    if (!currentTask) {
      setTaskInfo(null);
      return undefined;
    }

    let mounted = true;
    const fetchTaskInfo = async () => {
      try {
        const info = await getJobStatusV2(currentTask);
        if (mounted) setTaskInfo(info);
      } catch (error) {
        if (mounted) setTaskInfo(null);
      }
    };

    fetchTaskInfo();
    return () => {
      mounted = false;
    };
  }, [currentTask]);

  const taskStateLabel =
    taskInfo?.status === "completed"
      ? "Completed"
      : taskInfo?.status === "failed"
        ? "Failed"
        : "Processing";

  return (
    <header className="sticky top-0 z-50 border-b border-black/5 bg-[rgba(255,253,248,0.76)] backdrop-blur-xl">
      <div className="container mx-auto max-w-7xl px-4 py-4">
        <div className="flex items-center justify-between">
          <motion.div
            className="flex cursor-pointer items-center space-x-3"
            onClick={onBackToUpload}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-brand shadow-card">
              <Video className="h-7 w-7 text-white" />
            </div>
            <div>
              <h1 className="font-display text-2xl font-bold tracking-tight text-ink-900">
                Video Summary Gor
              </h1>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-primary-700">
                Powered by Lewis
              </p>
            </div>
          </motion.div>

          {currentTask && (
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              className="hidden items-center space-x-3 rounded-2xl border border-primary-100 bg-white/90 px-4 py-2 shadow-soft lg:flex"
            >
              <div className="flex items-center space-x-2">
                <Loader2
                  className={`h-4 w-4 ${taskInfo?.status === "processing" ? "animate-spin text-primary-600" : "text-primary-600"}`}
                />
                <span className="text-sm font-semibold text-ink-900">{taskStateLabel}</span>
              </div>
              <div className="rounded-full bg-primary-50 px-3 py-1 text-xs font-medium text-primary-800">
                {taskInfo?.filename || `${currentTask.slice(0, 8)}...`}
              </div>
            </motion.div>
          )}

          <nav className="flex items-center space-x-3">
            {currentTask && currentView !== "processing" && (
              <NavButton
                icon={<Clock className="h-5 w-5" />}
                label="Job Status"
                active={false}
                onClick={onBackToProcessing}
                variant="processing"
              />
            )}

            <NavButton
              icon={<Upload className="h-5 w-5" />}
              label="Upload"
              active={currentView === "upload"}
              onClick={() => onNavigate("upload")}
            />

            <NavButton
              icon={<History className="h-5 w-5" />}
              label="History"
              active={currentView === "history"}
              onClick={() => onNavigate("history")}
            />
          </nav>
        </div>
      </div>
    </header>
  );
}

function NavButton({ icon, label, active, onClick, variant = "default" }) {
  const getButtonStyles = () => {
    if (variant === "processing") {
      return "bg-accent-400 text-ink-900 shadow-card hover:bg-accent-300";
    }

    return active
      ? "bg-ink-900 text-white shadow-card"
      : "bg-white/90 text-ink-700 ring-1 ring-black/5 hover:bg-white";
  };

  return (
    <motion.button
      onClick={onClick}
      className={`flex items-center space-x-2 rounded-xl px-4 py-2.5 font-semibold transition-colors ${getButtonStyles()}`}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
    >
      {icon}
      <span className="hidden sm:inline">{label}</span>
    </motion.button>
  );
}

export default Header;
