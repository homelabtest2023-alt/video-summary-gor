import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { AlertCircle, CheckCircle2, Cpu, Film, Loader2, RefreshCcw, Upload } from "lucide-react";
import { useNavigate } from "react-router-dom";

import {
  getAppSettingsV2,
  getHealthV2,
  getModelsV2,
  runNpuSelfCheckV2,
  updateAppSettingsV2,
  uploadVideoV2,
} from "../api/v2Service";
import WorkspaceShell from "./WorkspaceShell";

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const DEFAULT_WHISPER_CATALOG = {
  "faster-whisper": {
    backend: "faster-whisper",
    available: true,
    devices: ["auto", "cpu", "cuda"],
    model_sizes: ["small", "medium", "large-v3"],
    message: "",
  },
  "amd-whisper.cpp": {
    backend: "amd-whisper.cpp",
    available: false,
    devices: ["amd_npu"],
    model_sizes: ["base", "small", "medium"],
    message: "AMD whisper.cpp runtime not detected yet.",
  },
};

function UploadPage() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [probing, setProbing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [modelWarning, setModelWarning] = useState("");
  const [modelOptions, setModelOptions] = useState(null);
  const [llmModel, setLlmModel] = useState("");
  const [llmBaseUrl, setLlmBaseUrl] = useState("http://127.0.0.1:1234/v1");
  const [llmBaseUrlInput, setLlmBaseUrlInput] = useState("http://127.0.0.1:1234/v1");
  const [llmApiKey, setLlmApiKey] = useState("lm-studio");
  const [whisperBackend, setWhisperBackend] = useState("faster-whisper");
  const [whisperDevice, setWhisperDevice] = useState("auto");
  const [whisperModelSize, setWhisperModelSize] = useState("medium");
  const [npuChecking, setNpuChecking] = useState(false);
  const [npuCheckResult, setNpuCheckResult] = useState(null);

  const whisperCatalog = modelOptions?.whisper_catalog || DEFAULT_WHISPER_CATALOG;
  const activeWhisperProfile =
    whisperCatalog[whisperBackend] || whisperCatalog["faster-whisper"] || DEFAULT_WHISPER_CATALOG["faster-whisper"];
  const whisperBackendOptions = Object.values(whisperCatalog);
  const whisperDeviceOptions = activeWhisperProfile.devices || [];
  const whisperModelOptions = activeWhisperProfile.model_sizes || [];

  const probeModels = async ({ preserveError = false } = {}) => {
    const targetBaseUrl = (llmBaseUrlInput || llmBaseUrl || "").trim();
    if (!targetBaseUrl) {
      setModelWarning("Enter an OpenAI-compatible model server URL first.");
      return;
    }
    try {
      setProbing(true);
      setModelWarning("");
      setLlmBaseUrl(targetBaseUrl);
      const data = await getModelsV2({
        base_url: targetBaseUrl,
        api_key: llmApiKey,
        whisper_backend: whisperBackend,
      });
      setModelOptions(data);
      setLlmModel((current) => current || data.default_llm_model || "");
      if (!data.reachable) {
        setModelWarning(
          "Model server is not reachable right now. Transcript generation still works, and you can probe again after your LAN model server starts.",
        );
      }
      await updateAppSettingsV2({
        llm_base_url: targetBaseUrl,
        llm_api_key: llmApiKey,
        preferred_llm_model: llmModel || data.default_llm_model || "",
        whisper_backend: whisperBackend,
        whisper_device: whisperDevice,
        whisper_model_size: whisperModelSize,
      });
      if (!preserveError) setError("");
    } catch (err) {
      setModelOptions({
        llm_models: [],
        whisper_model_sizes: ["small", "medium", "large-v3"],
        whisper_catalog: DEFAULT_WHISPER_CATALOG,
      });
      setModelWarning(
        "Could not reach the model server. Transcript-only mode still works. Enter an OpenAI-compatible URL such as http://192.168.1.50:1234/v1 and click Probe Models.",
      );
      if (!preserveError) setError("");
    } finally {
      setProbing(false);
    }
  };

  const runNpuSelfCheck = async () => {
    try {
      setNpuChecking(true);
      const result = await runNpuSelfCheckV2({ model_size: whisperModelSize });
      setNpuCheckResult(result);
      try {
        const refreshed = await getModelsV2({
          base_url: (llmBaseUrlInput || llmBaseUrl || "").trim(),
          api_key: llmApiKey,
          whisper_backend: whisperBackend,
        });
        setModelOptions(refreshed);
      } catch {
        // leave the existing model state untouched
      }
    } catch (err) {
      setNpuCheckResult({
        ok: false,
        summary: err.message || "NPU self-check failed.",
        log_tail: [],
      });
    } finally {
      setNpuChecking(false);
    }
  };

  useEffect(() => {
    let mounted = true;

    const loadInitialState = async () => {
      try {
        const settings = await getAppSettingsV2();
        if (!mounted) return;
        const initialBaseUrl = settings.llm_base_url || "http://127.0.0.1:1234/v1";
        const initialApiKey = settings.llm_api_key || "lm-studio";
        const initialWhisperBackend = settings.whisper_backend || "faster-whisper";
        setLlmBaseUrl(initialBaseUrl);
        setLlmBaseUrlInput(initialBaseUrl);
        setLlmApiKey(initialApiKey);
        setLlmModel(settings.preferred_llm_model || "");
        setWhisperBackend(initialWhisperBackend);
        setWhisperDevice(settings.whisper_device || "auto");
        setWhisperModelSize(settings.whisper_model_size || "medium");
        try {
          const modelData = await getModelsV2({
            base_url: initialBaseUrl,
            api_key: initialApiKey,
            whisper_backend: initialWhisperBackend,
          });
          if (mounted) {
            setModelOptions(modelData);
          }
        } catch {
          if (mounted) {
            setModelOptions({ whisper_catalog: DEFAULT_WHISPER_CATALOG, llm_models: [] });
          }
        }
      } catch {
        // ignore and fall back to defaults
      }

      for (let attempt = 0; attempt < 6 && mounted; attempt += 1) {
        try {
          await getHealthV2();
          break;
        } catch {
          await wait(1000);
        }
      }
    };

    loadInitialState();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    const selectedBackendProfile = whisperCatalog[whisperBackend];
    if (!selectedBackendProfile) {
      setWhisperBackend("faster-whisper");
      return;
    }
    if (!selectedBackendProfile.available && whisperBackend !== "faster-whisper") {
      setWhisperBackend("faster-whisper");
    }
  }, [whisperBackend, whisperCatalog]);

  useEffect(() => {
    if (!whisperDeviceOptions.length || whisperDeviceOptions.includes(whisperDevice)) return;
    setWhisperDevice(whisperDeviceOptions[0]);
  }, [whisperBackend, whisperDevice, whisperDeviceOptions]);

  useEffect(() => {
    if (!whisperModelOptions.length || whisperModelOptions.includes(whisperModelSize)) return;
    setWhisperModelSize(whisperModelOptions[0]);
  }, [whisperBackend, whisperModelOptions, whisperModelSize]);

  const handleSelect = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setError("");
    setProgress(0);
  };

  const handleSubmit = async () => {
    if (!selectedFile) return;
    const targetBaseUrl = (llmBaseUrlInput || llmBaseUrl || "").trim();
    try {
      setUploading(true);
      setError("");
      const result = await uploadVideoV2(
        selectedFile,
        {
          llmModel,
          llmBaseUrl: targetBaseUrl,
          llmApiKey,
          whisperBackend,
          whisperDevice,
          whisperModelSize,
        },
        setProgress,
      );
      await updateAppSettingsV2({
        llm_base_url: targetBaseUrl,
        llm_api_key: llmApiKey,
        preferred_llm_model: llmModel,
        whisper_backend: whisperBackend,
        whisper_device: whisperDevice,
        whisper_model_size: whisperModelSize,
      });
      navigate(`/workspace/jobs/${result.task_id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <WorkspaceShell
      currentView="upload"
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
          className="rounded-[2rem] border border-black/5 bg-white/85 p-10 shadow-card backdrop-blur-xl"
        >
          <div className="mx-auto max-w-2xl text-center">
            <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-brand shadow-card">
              <Film className="h-10 w-10 text-white" />
            </div>
            <h2 className="mt-6 font-display text-4xl font-bold tracking-tight text-ink-900">
              Start With Transcript, Finish After Your Cloud Review
            </h2>
            <p className="mt-4 text-base leading-7 text-ink-600">
              Upload one video, transcribe it with faster-whisper, copy the timestamped transcript
              into your cloud model, then paste the optimized write-up back here to create the
              final local report with screenshots.
            </p>
          </div>

          <div className="mt-10 rounded-3xl border border-dashed border-primary-200 bg-primary-50/50 p-10 text-center">
            <input
              ref={fileInputRef}
              type="file"
              accept="video/*"
              className="hidden"
              onChange={(event) => handleSelect(event.target.files?.[0])}
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-3 rounded-2xl bg-ink-900 px-6 py-3 font-semibold text-white shadow-card transition hover:scale-[1.02]"
              disabled={uploading}
            >
              <Upload className="h-5 w-5" />
              <span>Select Video</span>
            </button>

            {selectedFile && (
              <div className="mx-auto mt-8 max-w-xl rounded-2xl bg-white p-5 text-left shadow-soft">
                <div className="font-semibold text-ink-900">{selectedFile.name}</div>
                <div className="mt-1 text-sm text-ink-600">
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                </div>
              </div>
            )}

            {uploading && (
              <div className="mx-auto mt-6 max-w-xl">
                <div className="mb-2 flex items-center justify-between text-sm text-ink-600">
                  <span>Uploading</span>
                  <span>{progress}%</span>
                </div>
                <div className="h-3 overflow-hidden rounded-full bg-white">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-primary-500 to-accent-400 transition-all"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            )}

        {error && <div className="mt-6 text-sm font-medium text-red-700">{error}</div>}
        {modelWarning && <div className="mt-6 text-sm font-medium text-amber-700">{modelWarning}</div>}

            <div className="mx-auto mt-8 grid max-w-4xl gap-4 text-left md:grid-cols-2">
              <label className="rounded-2xl bg-white p-5 shadow-soft md:col-span-2">
                <div className="flex items-center justify-between gap-3">
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                    LLM API Base URL
                  </div>
                  <button
                    type="button"
                    onClick={() => probeModels()}
                    disabled={probing}
                    className="inline-flex items-center gap-2 rounded-2xl border border-black/10 bg-sand-50 px-4 py-2 text-sm font-semibold text-ink-800 disabled:opacity-50"
                  >
                    {probing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCcw className="h-4 w-4" />}
                    Probe Models
                  </button>
                </div>
                <input
                  value={llmBaseUrlInput}
                  onChange={(event) => setLlmBaseUrlInput(event.target.value)}
                  placeholder="http://192.168.88.211:1234/v1"
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                />
                <p className="mt-2 text-xs leading-6 text-ink-500">
                  Supports local or LAN OpenAI-compatible servers such as LM Studio running on another device. `localhost` means this computer only.
                </p>
              </label>

              <label className="rounded-2xl bg-white p-5 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  LLM API Key
                </div>
                <input
                  value={llmApiKey}
                  onChange={(event) => setLlmApiKey(event.target.value)}
                  placeholder="lm-studio"
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                />
              </label>

              <label className="rounded-2xl bg-white p-5 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  LLM Model
                </div>
                <input
                  list="llm-model-options"
                  value={llmModel}
                  onChange={(event) => setLlmModel(event.target.value)}
                  placeholder="gemma-4-e4b-it"
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                />
                <datalist id="llm-model-options">
                  {(modelOptions?.llm_models || []).map((model) => (
                    <option key={model} value={model} />
                  ))}
                </datalist>
              </label>

              <label className="rounded-2xl bg-white p-5 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  Whisper Backend
                </div>
                <select
                  value={whisperBackend}
                  onChange={(event) => setWhisperBackend(event.target.value)}
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                >
                  {whisperBackendOptions.map((backend) => (
                    <option
                      key={backend.backend}
                      value={backend.backend}
                      disabled={!backend.available}
                    >
                      {backend.backend}
                      {!backend.available ? " (Unavailable)" : ""}
                    </option>
                  ))}
                </select>
                <p className="mt-2 text-xs leading-6 text-ink-500">
                  {activeWhisperProfile.message || "Choose the transcription backend for this machine."}
                </p>
              </label>

              <label className="rounded-2xl bg-white p-5 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  Whisper Device
                </div>
                <select
                  value={whisperDevice}
                  onChange={(event) => setWhisperDevice(event.target.value)}
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                >
                  {whisperDeviceOptions.map((device) => (
                    <option key={device} value={device}>
                      {device}
                    </option>
                  ))}
                </select>
              </label>

              <label className="rounded-2xl bg-white p-5 shadow-soft">
                <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                  Whisper Size
                </div>
                <select
                  value={whisperModelSize}
                  onChange={(event) => setWhisperModelSize(event.target.value)}
                  className="mt-3 w-full rounded-2xl border border-black/10 bg-sand-50 px-4 py-3 text-sm text-ink-900 outline-none"
                >
                  {whisperModelOptions.map((size) => (
                    <option key={size} value={size}>
                      {size}
                    </option>
                  ))}
                </select>
              </label>

              <div className="rounded-2xl bg-white p-5 shadow-soft md:col-span-2">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-[0.18em] text-ink-500">
                      AMD NPU Self-Check
                    </div>
                    <p className="mt-2 text-xs leading-6 text-ink-500">
                      Runs the bundled `whisper-cli` with the current AMD NPU model and confirms whether Vitis AI was actually loaded.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={runNpuSelfCheck}
                    disabled={npuChecking}
                    className="inline-flex items-center gap-2 rounded-2xl border border-black/10 bg-sand-50 px-4 py-2 text-sm font-semibold text-ink-800 disabled:opacity-50"
                  >
                    {npuChecking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Cpu className="h-4 w-4" />}
                    Run NPU Self-Check
                  </button>
                </div>

                {npuCheckResult && (
                  <div
                    className={`mt-4 rounded-2xl border p-4 ${
                      npuCheckResult.ok
                        ? "border-emerald-200 bg-emerald-50/80"
                        : "border-amber-200 bg-amber-50/80"
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      {npuCheckResult.ok ? (
                        <CheckCircle2 className="mt-0.5 h-5 w-5 text-emerald-600" />
                      ) : (
                        <AlertCircle className="mt-0.5 h-5 w-5 text-amber-600" />
                      )}
                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-ink-900">{npuCheckResult.summary}</div>
                        <div className="mt-3 grid gap-2 text-xs leading-6 text-ink-700 md:grid-cols-2">
                          <div>
                            Runtime: {npuCheckResult.runtime_path || "Not found"}
                          </div>
                          <div>
                            Model: {npuCheckResult.model_path || "Not found"}
                          </div>
                          <div>
                            Vitis AI loaded: {npuCheckResult.vitisai_loaded ? "Yes" : "No"}
                          </div>
                          <div>
                            Encoder completed: {npuCheckResult.vitisai_encode_completed ? "Yes" : "No"}
                          </div>
                          <div>
                            Transcript output: {npuCheckResult.transcript_generated ? "Yes" : "No"}
                          </div>
                          <div>
                            Return code: {npuCheckResult.returncode ?? "n/a"}
                          </div>
                        </div>
                        {npuCheckResult.log_tail?.length ? (
                          <pre className="mt-4 overflow-x-auto rounded-2xl bg-white/80 p-4 text-xs leading-6 text-ink-700">
                            {npuCheckResult.log_tail.join("\n")}
                          </pre>
                        ) : null}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="mt-8 flex items-center justify-center gap-4">
              <button
                onClick={handleSubmit}
                disabled={!selectedFile || uploading}
                className="inline-flex items-center gap-3 rounded-2xl bg-primary-600 px-6 py-3 font-semibold text-white shadow-card disabled:cursor-not-allowed disabled:opacity-50"
              >
                {uploading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Upload className="h-5 w-5" />}
                <span>{uploading ? "Starting Job..." : "Generate Transcript"}</span>
              </button>

              <button
                onClick={() => navigate("/workspace/history")}
                className="rounded-2xl border border-black/10 bg-white px-6 py-3 font-semibold text-ink-700 shadow-soft"
              >
                View History
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </WorkspaceShell>
  );
}

export default UploadPage;
