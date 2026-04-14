import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Clock3, FileText, Image as ImageIcon, Sparkles } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useNavigate, useParams } from "react-router-dom";

import { resolveBackendUrl, rewriteMarkdownAssetUrls } from "../api/runtimeConfig";
import { getReportV2 } from "../api/v2Service";
import WorkspaceShell from "./WorkspaceShell";

const formatTimeRange = (start, end) => {
  if (typeof start !== "number" || typeof end !== "number") return "Timestamp unavailable";
  const format = (value) => {
    const total = Math.max(Math.floor(value), 0);
    const hours = Math.floor(total / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    const seconds = total % 60;
    return hours
      ? `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`
      : `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  };
  return `${format(start)} - ${format(end)}`;
};

function ReportPage() {
  const navigate = useNavigate();
  const { taskId } = useParams();
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const data = await getReportV2(taskId);
        setReport(data);
        setError("");
      } catch (err) {
        setError(err.message);
      }
    };
    load();
  }, [taskId]);

  return (
    <WorkspaceShell
      currentView="report"
      currentTask={taskId}
      onNavigate={(view) => {
        if (view === "history") navigate("/workspace/history");
        if (view === "upload") navigate("/workspace/upload");
      }}
      onBackToUpload={() => navigate("/workspace/upload")}
      onBackToProcessing={() => navigate(`/workspace/jobs/${taskId}`)}
    >
      <div className="mx-auto max-w-6xl space-y-8">
        {error && (
          <div className="rounded-3xl border border-red-200 bg-red-50 p-6 text-red-800">{error}</div>
        )}

        {report && (
          <>
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
            >
              <h1 className="font-display text-4xl font-bold text-ink-900">{report.filename}</h1>
              <div className="mt-4 flex flex-wrap gap-4 text-sm text-ink-600">
                <span>Status: {report.status}</span>
                <span>Created: {new Date(report.created_at).toLocaleString()}</span>
                {report.completed_at && (
                  <span>Completed: {new Date(report.completed_at).toLocaleString()}</span>
                )}
                {report.transcript?.segments && <span>Segments: {report.transcript.segments.length}</span>}
              </div>
            </motion.div>

            <div className="grid gap-8 lg:grid-cols-[1.25fr_0.75fr]">
              <div className="space-y-8">
                {report.report_document && (
                  <motion.div
                    initial={{ opacity: 0, y: 16 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
                  >
                    <div className="mb-6 flex items-center gap-3">
                      <Sparkles className="h-5 w-5 text-primary-600" />
                      <h2 className="text-xl font-semibold text-ink-900">Structured Highlights</h2>
                    </div>

                    <div className="rounded-3xl bg-sand-100/80 p-6">
                      <div className="text-xs font-semibold uppercase tracking-[0.2em] text-ink-500">
                        Executive Summary
                      </div>
                      <p className="mt-3 text-base leading-7 text-ink-800">
                        {report.report_document.executive_summary || "No summary available."}
                      </p>
                    </div>

                    <div className="mt-6 space-y-5">
                      {report.report_document.sections?.map((section) => (
                        <div key={section.heading} className="rounded-3xl bg-white p-6 shadow-soft">
                          <div className="flex flex-wrap items-start justify-between gap-4">
                            <div>
                              <h3 className="text-lg font-semibold text-ink-900">{section.heading}</h3>
                              <div className="mt-2 inline-flex items-center gap-2 rounded-full bg-sand-100 px-3 py-1 text-sm text-ink-700">
                                <Clock3 className="h-4 w-4" />
                                <span>{formatTimeRange(section.start, section.end)}</span>
                              </div>
                            </div>
                          </div>

                          <p className="mt-4 text-base leading-7 text-ink-700">{section.summary}</p>

                          {section.screenshots?.length > 0 && (
                            <div className="mt-5 grid gap-4 sm:grid-cols-2">
                              {section.screenshots.map((url) => (
                                <div key={url} className="overflow-hidden rounded-2xl bg-sand-100">
                                  <img src={resolveBackendUrl(url)} alt={section.heading} className="w-full object-cover" />
                                </div>
                              ))}
                            </div>
                          )}

                        </div>
                      ))}
                    </div>
                  </motion.div>
                )}

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
              >
                <div className="mb-6 flex items-center gap-3">
                  <FileText className="h-5 w-5 text-primary-600" />
                  <h2 className="text-xl font-semibold text-ink-900">Markdown Report</h2>
                </div>
                <div className="prose prose-slate max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {rewriteMarkdownAssetUrls(report.report_markdown)}
                  </ReactMarkdown>
                </div>
              </motion.div>
              </div>

              <div className="space-y-8">
                <motion.div
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
                >
                  <div className="mb-6 flex items-center gap-3">
                    <ImageIcon className="h-5 w-5 text-primary-600" />
                    <h2 className="text-xl font-semibold text-ink-900">Screenshots</h2>
                  </div>
                  <div className="space-y-4">
                    {report.screenshots?.length ? (
                      report.screenshots.map((shot) => (
                        <div key={shot.url} className="overflow-hidden rounded-2xl bg-sand-100 shadow-soft">
                          <img src={resolveBackendUrl(shot.url)} alt={shot.name} className="w-full object-cover" />
                          <div className="p-3 text-sm text-ink-700">{shot.name}</div>
                        </div>
                      ))
                    ) : (
                      <div className="rounded-2xl bg-sand-100 p-4 text-sm text-ink-600">
                        No screenshots available yet.
                      </div>
                    )}
                  </div>
                </motion.div>

                {report.key_moments?.length > 0 && (
                  <motion.div
                    initial={{ opacity: 0, y: 16 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
                  >
                    <div className="mb-6 flex items-center gap-3">
                      <Clock3 className="h-5 w-5 text-primary-600" />
                      <h2 className="text-xl font-semibold text-ink-900">Grounded Moments</h2>
                    </div>
                    <div className="space-y-4">
                      {report.key_moments.map((moment) => (
                        <div key={`${moment.key_point_title}-${moment.start}`} className="rounded-2xl bg-sand-100/80 p-4">
                          <div className="font-medium text-ink-900">{moment.key_point_title}</div>
                          <div className="mt-2 text-sm text-ink-700">
                            {formatTimeRange(moment.start, moment.end)}
                          </div>
                          {moment.capture_error && (
                            <div className="mt-2 text-sm text-red-700">{moment.capture_error}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  </motion.div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </WorkspaceShell>
  );
}

export default ReportPage;
