import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, Clipboard, Languages, Loader2, Sparkles } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";

import { createManualReportV2, getJobStatusV2, getTranscriptV2 } from "../api/v2Service";
import WorkspaceShell from "./WorkspaceShell";

function JobStatusPage() {
  const navigate = useNavigate();
  const { taskId } = useParams();
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [transcript, setTranscript] = useState(null);
  const [manualAnalysis, setManualAnalysis] = useState("");
  const [manualBusy, setManualBusy] = useState(false);
  const [manualMessage, setManualMessage] = useState("");

  useEffect(() => {
    if (!taskId) return undefined;

    let mounted = true;
    const poll = async () => {
      try {
        const data = await getJobStatusV2(taskId);
        if (!mounted) return;
        setJob(data);
        setError("");
        if (data.artifacts?.transcript_path) {
          try {
            const transcriptData = await getTranscriptV2(taskId);
            if (mounted) {
              setTranscript(transcriptData);
            }
          } catch {
            if (mounted) {
              setTranscript(null);
            }
          }
        }
      } catch (err) {
        if (!mounted) return;
        setError(err.message);
      }
    };

    poll();
    const timer = setInterval(poll, 2500);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [taskId]);

  const statusTone =
    job?.status === "failed"
      ? "text-red-700"
      : job?.status === "completed" || job?.status === "awaiting_manual_report"
        ? "text-green-700"
        : "text-primary-700";

  const copyTranscript = async () => {
    if (!transcript?.preview_text) return;
    await navigator.clipboard.writeText(transcript.preview_text);
    setManualMessage("Transcript copied. You can paste it into your cloud model prompt.");
  };

  const buildPromptedTranscript = (language) => {
    const transcriptText = transcript?.preview_text || "";
    if (language === "zh-Hant") {
      return [
        "請以繁體中文分析並整理以下逐字稿，保留原本時間截並按主題整理輸出。",
        "要求：",
        "1. 每個重點都必須保留明確時間範圍，例如 00:35-01:12。",
        "2. 請使用清晰的主題標題與精簡摘要。",
        "3. 不要虛構逐字稿裡沒有提到的內容。",
        "4. 建議輸出格式如下：",
        "## 主題名稱",
        "00:35-01:12",
        "重點摘要",
        "",
        "以下是逐字稿：",
        transcriptText,
      ].join("\n");
    }

    return [
      "Analyze and organize the following transcript in English while preserving the original timestamps.",
      "Requirements:",
      "1. Keep an explicit time range for every key point, for example 00:35-01:12.",
      "2. Group the content into clear topic headings with concise summaries.",
      "3. Do not invent information that is not supported by the transcript.",
      "4. Preferred output format:",
      "## Topic Name",
      "00:35-01:12",
      "Key summary",
      "",
      "Transcript:",
      transcriptText,
    ].join("\n");
  };

  const copyPromptedTranscript = async (language) => {
    if (!transcript?.preview_text) return;
    await navigator.clipboard.writeText(buildPromptedTranscript(language));
    setManualMessage(
      language === "zh-Hant"
        ? "已複製繁體中文提示詞與帶時間截的逐字稿。"
        : "Copied the English prompt and timestamped transcript.",
    );
  };

  const submitManualReport = async () => {
    if (!manualAnalysis.trim()) return;
    try {
      setManualBusy(true);
      const result = await createManualReportV2(taskId, manualAnalysis);
      setManualMessage(result.message);
      navigate(`/workspace/reports/${taskId}`);
    } catch (err) {
      setManualMessage(err.message);
    } finally {
      setManualBusy(false);
    }
  };

  return (
    <WorkspaceShell
      currentView="processing"
      currentTask={taskId}
      onNavigate={(view) => {
        if (view === "history") navigate("/workspace/history");
        if (view === "upload") navigate("/workspace/upload");
      }}
      onBackToUpload={() => navigate("/workspace/upload")}
      onBackToProcessing={() => navigate(`/workspace/jobs/${taskId}`)}
    >
      <div className="mx-auto max-w-6xl space-y-8">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-[2rem] border border-black/5 bg-white/85 p-10 shadow-card backdrop-blur-xl"
        >
          <div className="text-center">
            {job?.status === "failed" ? (
              <AlertTriangle className="mx-auto h-16 w-16 text-red-500" />
            ) : job?.status === "completed" || job?.status === "awaiting_manual_report" ? (
              <CheckCircle2 className="mx-auto h-16 w-16 text-green-500" />
            ) : (
              <Loader2 className="mx-auto h-16 w-16 animate-spin text-primary-500" />
            )}

            <h2 className="mt-6 font-display text-3xl font-bold text-ink-900">
              {job?.status === "failed"
                ? "Job Failed"
                : job?.status === "completed" || job?.status === "awaiting_manual_report"
                  ? "Transcript Ready"
                  : "Processing Video"}
            </h2>
            <p className={`mt-3 text-base font-medium ${statusTone}`}>
              {job?.message || "Waiting for status..."}
            </p>
            {error && <p className="mt-3 text-sm text-red-700">{error}</p>}
          </div>

          <div className="mt-10 rounded-3xl bg-sand-100/80 p-6">
            <div className="flex items-center justify-between text-sm text-ink-600">
              <span>Progress</span>
              <span>{job?.progress ?? 0}%</span>
            </div>
            <div className="mt-3 h-3 overflow-hidden rounded-full bg-white">
              <div
                className="h-full rounded-full bg-gradient-to-r from-primary-500 to-accent-400 transition-all"
                style={{ width: `${job?.progress ?? 0}%` }}
              />
            </div>

            <div className="mt-6 grid gap-4 text-sm text-ink-700 md:grid-cols-3">
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.2em] text-ink-500">Task</div>
                <div className="mt-2 break-all font-medium">{taskId}</div>
              </div>
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.2em] text-ink-500">File</div>
                <div className="mt-2 font-medium">{job?.filename || "Unknown"}</div>
              </div>
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.2em] text-ink-500">Models</div>
                <div className="mt-2 font-medium">
                  {job?.options?.whisper_backend || "faster-whisper"} / {job?.options?.whisper_device || "auto"} / {job?.options?.whisper_model_size || "medium"}
                </div>
                <div className="mt-2 text-xs text-ink-500">
                  LLM: {job?.options?.llm_model || "default"}
                </div>
              </div>
            </div>

            {job?.error && (
              <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
                {job.error}
              </div>
            )}
          </div>
        </motion.div>

        {transcript && (
          <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
            >
              <div className="mb-6 flex items-center justify-between gap-4">
                <div>
                  <h3 className="text-xl font-semibold text-ink-900">Timestamped Transcript Preview</h3>
                  <p className="mt-2 text-sm text-ink-600">
                    Copy the transcript together with a ready-made prompt for your cloud model.
                  </p>
                </div>
                <div className="flex flex-wrap gap-3">
                  <button
                    onClick={() => copyPromptedTranscript("zh-Hant")}
                    className="inline-flex items-center gap-2 rounded-2xl bg-ink-900 px-4 py-3 text-sm font-semibold text-white"
                  >
                    <Languages className="h-4 w-4" />
                    繁體中文
                  </button>
                  <button
                    onClick={() => copyPromptedTranscript("en")}
                    className="inline-flex items-center gap-2 rounded-2xl bg-primary-600 px-4 py-3 text-sm font-semibold text-white"
                  >
                    <Languages className="h-4 w-4" />
                    English
                  </button>
                  <button
                    onClick={copyTranscript}
                    className="inline-flex items-center gap-2 rounded-2xl border border-black/10 bg-white px-4 py-3 text-sm font-semibold text-ink-800"
                  >
                    <Clipboard className="h-4 w-4" />
                    Raw Text
                  </button>
                </div>
              </div>

              <div className="rounded-3xl bg-sand-100/80 p-5">
                <div className="mb-3 text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  Prompt Hint
                </div>
                <p className="text-sm leading-7 text-ink-700">{transcript.copy_prompt_hint}</p>
              </div>

              <textarea
                readOnly
                value={transcript.preview_text}
                className="mt-6 min-h-[28rem] w-full rounded-3xl border border-black/10 bg-sand-50 p-5 text-sm leading-7 text-ink-800 outline-none"
              />
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-[2rem] border border-black/5 bg-white/85 p-8 shadow-card backdrop-blur-xl"
            >
              <div className="mb-6 flex items-center gap-3">
                <Sparkles className="h-5 w-5 text-primary-600" />
                <h3 className="text-xl font-semibold text-ink-900">Paste External Analysis</h3>
              </div>

              <p className="text-sm leading-7 text-ink-600">
                Paste the external model output here. Keep explicit time ranges such as
                `00:35-01:12` or `01:02:10 to 01:03:00`. We will use those ranges to capture
                screenshots, then let the local small model shape the final report.
              </p>

              <textarea
                value={manualAnalysis}
                onChange={(event) => setManualAnalysis(event.target.value)}
                placeholder={"## Topic A\n00:35-01:12\nShort summary of the key point.\n\n## Topic B\n01:24-02:03\nAnother summary."}
                className="mt-6 min-h-[22rem] w-full rounded-3xl border border-black/10 bg-sand-50 p-5 text-sm leading-7 text-ink-800 outline-none"
              />

              {manualMessage && <div className="mt-4 text-sm text-ink-700">{manualMessage}</div>}

              <div className="mt-6 flex gap-3">
                <button
                  onClick={submitManualReport}
                  disabled={!manualAnalysis.trim() || manualBusy}
                  className="rounded-2xl bg-primary-600 px-5 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {manualBusy ? "Generating..." : "Generate Manual Report"}
                </button>
                {job?.status === "completed" && (
                  <button
                    onClick={() => navigate(`/workspace/reports/${taskId}`)}
                    className="rounded-2xl border border-black/10 bg-white px-5 py-3 font-semibold text-ink-800"
                  >
                    Open Current Report
                  </button>
                )}
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </WorkspaceShell>
  );
}

export default JobStatusPage;
