import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useParams, useNavigate } from "react-router-dom";
import Header from "./Header";
import VideoUpload from "./VideoUpload";
import ProcessingStatus from "./ProcessingStatus";
import ReportViewer from "./ReportViewer";
import HistoryList from "./HistoryList";
import { getTaskReport } from "../api/videoService";

const STORAGE_KEY = "videodevour_current_task";

const saveTaskToStorage = (taskId, status = "processing", startTime = null) => {
  if (taskId) {
    const existing = loadTaskFromStorage();
    const taskData = {
      taskId,
      status,
      timestamp: Date.now(),
      startTime: startTime || existing?.startTime || Date.now(),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(taskData));
  }
};

const loadTaskFromStorage = () => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      const taskData = JSON.parse(stored);
      const isExpired = Date.now() - taskData.timestamp > 24 * 60 * 60 * 1000;
      if (!isExpired) {
        return taskData;
      }
      localStorage.removeItem(STORAGE_KEY);
    }
  } catch (error) {
    console.error("加载任务状态失败:", error);
    localStorage.removeItem(STORAGE_KEY);
  }
  return null;
};

const clearTaskFromStorage = () => {
  localStorage.removeItem(STORAGE_KEY);
};

function MainApp({ initialView = "upload" }) {
  const { taskId: urlTaskId } = useParams();
  const navigate = useNavigate();
  const [currentView, setCurrentView] = useState(initialView);
  const [currentTask, setCurrentTask] = useState(null);
  const [selectedReport, setSelectedReport] = useState(null);

  useEffect(() => {
    if (urlTaskId) {
      if (initialView === "report") {
        setCurrentTask(null);
      } else {
        setCurrentTask(urlTaskId);
        saveTaskToStorage(
          urlTaskId,
          initialView === "processing" ? "processing" : "completed",
        );
      }
    } else {
      const storedTask = loadTaskFromStorage();
      if (storedTask && storedTask.taskId) {
        if (storedTask.status === "completed") {
          setCurrentTask(null);
          clearTaskFromStorage();
        } else {
          setCurrentTask(storedTask.taskId);
          if (storedTask.status === "processing" && initialView === "upload") {
            setCurrentView("processing");
          }
        }
      }
    }
  }, [initialView, urlTaskId]);

  const handleUploadSuccess = (taskId) => {
    setCurrentTask(taskId);
    setCurrentView("processing");
    saveTaskToStorage(taskId, "processing");
    navigate(`/processing/${taskId}`);
  };

  const handleProcessingComplete = async (report) => {
    try {
      const detailedReport = await getTaskReport(currentTask);
      setSelectedReport(detailedReport);
      setCurrentView("report");

      if (currentTask) {
        navigate(`/report/${currentTask}`);
        setCurrentTask(null);
        clearTaskFromStorage();
      }
    } catch (error) {
      console.error("获取报告详情失败:", error);
      setSelectedReport(report);
      setCurrentView("report");

      if (currentTask) {
        navigate(`/report/${currentTask}`);
        setCurrentTask(null);
        clearTaskFromStorage();
      }
    }
  };

  const handleViewReport = async (report) => {
    try {
      const detailedReport = await getTaskReport(report.taskId || report.id);
      setSelectedReport(detailedReport);
      setCurrentView("report");
      if (report.taskId || report.id) {
        navigate(`/report/${report.taskId || report.id}`);
      }
    } catch (error) {
      console.error("获取报告详情失败:", error);
      setSelectedReport(report);
      setCurrentView("report");
      if (report.taskId || report.id) {
        navigate(`/report/${report.taskId || report.id}`);
      }
    }
  };

  useEffect(() => {
    if (urlTaskId && initialView === "report") {
      const loadReport = async () => {
        try {
          const detailedReport = await getTaskReport(urlTaskId);
          setSelectedReport(detailedReport);
        } catch (error) {
          console.error("加载报告失败:", error);
        }
      };
      loadReport();
    }
  }, [urlTaskId, initialView]);

  const handleBackToUpload = () => {
    setCurrentView("upload");
    setCurrentTask(null);
    setSelectedReport(null);
    clearTaskFromStorage();
    navigate("/upload");
  };

  const handleViewHistory = () => {
    setCurrentView("history");
    navigate("/history");
  };

  const handleBackToProcessing = () => {
    if (currentTask) {
      setCurrentView("processing");
      navigate(`/processing/${currentTask}`);
    }
  };

  const handleTaskDeleted = () => {
    setCurrentTask(null);
    setSelectedReport(null);
    clearTaskFromStorage();
    setCurrentView("upload");
    navigate("/upload");
  };

  useEffect(() => {
    if (currentTask) {
      const storedTask = loadTaskFromStorage();
      const currentStatus = storedTask?.status || "processing";
      saveTaskToStorage(currentTask, currentStatus);
    }
  }, [currentTask]);

  return (
    <div className="min-h-screen bg-gradient-hero flex flex-col">
      <Header
        currentView={currentView}
        onNavigate={setCurrentView}
        onBackToUpload={handleBackToUpload}
        currentTask={currentTask}
        onBackToProcessing={handleBackToProcessing}
      />

      <main className="container mx-auto max-w-7xl flex-grow px-4 py-8">
        <AnimatePresence mode="wait">
          {currentView === "upload" && (
            <VideoUpload
              onUploadSuccess={handleUploadSuccess}
              onViewHistory={handleViewHistory}
              currentTask={currentTask}
              onBackToProcessing={handleBackToProcessing}
            />
          )}

          {currentView === "processing" && (
            <motion.div
              key="processing"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ProcessingStatus
                taskId={currentTask}
                onComplete={handleProcessingComplete}
                onCancel={handleBackToUpload}
              />
            </motion.div>
          )}

          {currentView === "report" && (
            <motion.div
              key="report"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ReportViewer report={selectedReport} onBack={handleBackToUpload} />
            </motion.div>
          )}

          {currentView === "history" && (
            <motion.div
              key="history"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <HistoryList
                onViewReport={handleViewReport}
                onBack={handleBackToUpload}
                onBackToProcessing={handleTaskDeleted}
                currentTask={currentTask}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="mt-auto border-t border-black/5 bg-white/60 py-8 backdrop-blur-xl">
        <div className="text-center text-sm text-ink-600">
          <p className="font-display text-lg font-semibold text-ink-900">Video Summary Gor</p>
          <p className="mt-2">把视频拆成结构、摘要、关键画面与可编辑报告。</p>
          <p className="mt-2 text-xs font-semibold uppercase tracking-[0.24em] text-primary-700">
            Powered by Lewis
          </p>
        </div>
      </footer>
    </div>
  );
}

export default MainApp;
