import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BrainCircuit,
  Clock3,
  FileText,
  Image,
  LayoutPanelLeft,
  PlayCircle,
  ShieldCheck,
  Sparkles,
  Upload,
  Video,
} from "lucide-react";

const featureCards = [
  {
    icon: <Video className="h-6 w-6" />,
    title: "Transcript-First Pipeline",
    description:
      "Start with clean audio extraction and timestamped transcription before asking the model to summarize anything.",
  },
  {
    icon: <BrainCircuit className="h-6 w-6" />,
    title: "Grounded Key Points",
    description:
      "The report is built from transcript evidence and segment IDs, so the model is pushed to stay anchored to the source.",
  },
  {
    icon: <Image className="h-6 w-6" />,
    title: "Screenshot Evidence",
    description:
      "Each highlight can be paired with a frame captured from the grounded time range instead of guessed chapter images.",
  },
  {
    icon: <LayoutPanelLeft className="h-6 w-6" />,
    title: "Report-Ready Output",
    description:
      "The result is a structured report that is easier to review, edit, and publish than a plain transcript dump.",
  },
];

const workflow = [
  "Upload one video and create a job.",
  "Extract audio with ffmpeg and transcribe with faster-whisper.",
  "Ask the LLM for key points with transcript evidence.",
  "Ground those highlights to timestamps and capture screenshots.",
  "Assemble a complete report with text, timing, and images.",
];

function LandingPage() {
  const navigate = useNavigate();
  const [scrollY, setScrollY] = useState(0);

  useEffect(() => {
    const handleScroll = () => setScrollY(window.scrollY);
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-hero text-ink-900">
      <nav
        className={`fixed left-0 right-0 top-0 z-50 transition-all duration-300 ${
          scrollY > 40
            ? "border-b border-black/5 bg-[rgba(255,253,248,0.86)] backdrop-blur-xl"
            : "bg-transparent"
        }`}
      >
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <button onClick={() => navigate("/")} className="flex items-center gap-3 text-left">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-brand shadow-card">
              <Video className="h-6 w-6 text-white" />
            </div>
            <div>
              <div className="font-display text-2xl font-bold tracking-tight">Video Summary Gor</div>
              <div className="text-xs font-semibold uppercase tracking-[0.24em] text-primary-700">
                Powered by Lewis
              </div>
            </div>
          </button>

          <div className="hidden items-center gap-4 md:flex">
            <button
              onClick={() => navigate("/workspace/history")}
              className="rounded-full px-4 py-2 text-sm font-semibold text-ink-700 transition hover:bg-white/70"
            >
              History
            </button>
            <button
              onClick={() => navigate("/workspace/upload")}
              className="rounded-full bg-ink-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-ink-800"
            >
              Open Workspace
            </button>
          </div>
        </div>
      </nav>

      <section className="hero-mesh relative overflow-hidden px-6 pb-20 pt-32">
        <div className="pointer-events-none absolute inset-0">
          <div className="absolute left-[8%] top-24 h-56 w-56 rounded-full bg-primary-300/20 blur-3xl" />
          <div className="absolute bottom-16 right-[8%] h-64 w-64 rounded-full bg-accent-300/25 blur-3xl" />
        </div>

        <div className="relative mx-auto grid max-w-7xl gap-10 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary-100 bg-white/75 px-4 py-2 text-sm font-semibold text-primary-800 shadow-soft backdrop-blur">
              <Sparkles className="h-4 w-4" />
              Rebuilt for a cleaner transcript workflow
            </div>

            <h1 className="font-display max-w-4xl text-5xl font-bold leading-[1.02] tracking-tight text-ink-900 md:text-7xl">
              Turn long-form video into a report you can
              <span className="bg-gradient-brand-horizontal bg-clip-text text-transparent"> read, trust, and reuse.</span>
            </h1>

            <p className="mt-8 max-w-2xl text-lg leading-8 text-ink-600 md:text-xl">
              Video Summary Gor V2 keeps the UI spirit of the original project, but replaces the
              brittle outline-matching pipeline with a transcript-first flow built around ffmpeg,
              faster-whisper, grounded evidence, and screenshot-backed reporting.
            </p>

            <div className="mt-10 flex flex-col gap-4 sm:flex-row">
              <button
                onClick={() => navigate("/workspace/upload")}
                className="inline-flex items-center justify-center gap-2 rounded-2xl bg-ink-900 px-7 py-4 text-base font-semibold text-white shadow-card transition hover:-translate-y-0.5 hover:bg-ink-800"
              >
                <Upload className="h-5 w-5" />
                Start Upload
                <ArrowRight className="h-5 w-5" />
              </button>
              <button
                onClick={() => navigate("/workspace/history")}
                className="inline-flex items-center justify-center gap-2 rounded-2xl border border-black/10 bg-white/85 px-7 py-4 text-base font-semibold text-ink-800 shadow-soft transition hover:-translate-y-0.5 hover:bg-white"
              >
                <Clock3 className="h-5 w-5" />
                View History
              </button>
            </div>

            <div className="mt-10 flex flex-wrap gap-3 text-sm text-ink-600">
              <span className="rounded-full bg-white/80 px-4 py-2 shadow-soft">ffmpeg</span>
              <span className="rounded-full bg-white/80 px-4 py-2 shadow-soft">faster-whisper</span>
              <span className="rounded-full bg-white/80 px-4 py-2 shadow-soft">OpenAI-compatible LLM</span>
            </div>
          </div>

          <div className="glass-panel rounded-[32px] p-6 md:p-8">
            <div className="rounded-[28px] bg-ink-900 p-6 text-white shadow-card">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-white/60">
                    Workflow
                  </p>
                  <h2 className="mt-2 font-display text-2xl font-bold">Report Flow</h2>
                </div>
                <PlayCircle className="h-10 w-10 text-accent-300" />
              </div>

              <div className="mt-6 space-y-4">
                {workflow.map((item, index) => (
                  <div
                    key={item}
                    className="flex items-start gap-4 rounded-2xl border border-white/10 bg-white/5 px-4 py-4"
                  >
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-300 text-sm font-bold text-ink-900">
                      {index + 1}
                    </div>
                    <p className="text-sm leading-6 text-white/82">{item}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-5 grid gap-4 sm:grid-cols-3">
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-700">
                  Input
                </p>
                <p className="mt-2 text-sm text-ink-700">Video files and recordings</p>
              </div>
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-700">
                  Process
                </p>
                <p className="mt-2 text-sm text-ink-700">Transcribe, summarize, ground, capture</p>
              </div>
              <div className="rounded-2xl bg-white p-4 shadow-soft">
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-700">
                  Output
                </p>
                <p className="mt-2 text-sm text-ink-700">Structured report with screenshots</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="px-6 py-20">
        <div className="mx-auto max-w-7xl">
          <div className="mb-12 flex items-end justify-between gap-6">
            <div>
              <p className="section-caption">Core Features</p>
              <h2 className="mt-3 font-display text-4xl font-bold tracking-tight md:text-5xl">
                Keep the visual polish, rebuild the engine underneath.
              </h2>
            </div>
            <p className="hidden max-w-md text-sm leading-7 text-ink-600 lg:block">
              The new workspace focuses on reliability first: transcript evidence, deterministic
              timestamp grounding, and reports that stay close to the source material.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
            {featureCards.map((card) => (
              <div
                key={card.title}
                className="glass-panel rounded-[28px] p-6 transition duration-300 hover:-translate-y-1"
              >
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-brand text-white shadow-soft">
                  {card.icon}
                </div>
                <h3 className="mt-5 text-xl font-bold text-ink-900">{card.title}</h3>
                <p className="mt-3 text-sm leading-7 text-ink-600">{card.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="px-6 pb-20">
        <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[0.95fr_1.05fr]">
          <div className="glass-panel rounded-[32px] p-8">
            <p className="section-caption">Why This Version</p>
            <h2 className="mt-3 font-display text-3xl font-bold tracking-tight md:text-4xl">
              Less guessing, more traceable evidence.
            </h2>
            <div className="mt-8 space-y-5">
              <div className="rounded-2xl bg-white/90 p-5 shadow-soft">
                <div className="flex items-center gap-3">
                  <ShieldCheck className="h-5 w-5 text-primary-700" />
                  <p className="font-semibold text-ink-900">More controllable pipeline</p>
                </div>
                <p className="mt-2 text-sm leading-7 text-ink-600">
                  Audio extraction, transcription, grounding, and screenshots are explicit steps,
                  so debugging and improving quality is much easier.
                </p>
              </div>
              <div className="rounded-2xl bg-white/90 p-5 shadow-soft">
                <div className="flex items-center gap-3">
                  <FileText className="h-5 w-5 text-primary-700" />
                  <p className="font-semibold text-ink-900">Outputs built for editing</p>
                </div>
                <p className="mt-2 text-sm leading-7 text-ink-600">
                  Reports now carry timing, evidence, and screenshots in a shape that can be
                  reviewed or extended without reverse-engineering the pipeline.
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-[32px] bg-ink-900 p-8 text-white shadow-card">
            <p className="section-caption !text-accent-300">Workspace</p>
            <h2 className="mt-3 font-display text-3xl font-bold tracking-tight md:text-4xl">
              Ready for the new transcript-first flow
            </h2>
            <div className="mt-8 space-y-4">
              <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
                <p className="text-sm font-semibold text-accent-300">Frontend</p>
                <code className="mt-2 block text-sm text-white/88">cd frontend && npm run dev</code>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
                <p className="text-sm font-semibold text-accent-300">Backend</p>
                <code className="mt-2 block text-sm text-white/88">
                  python -m uvicorn backend.api.main:app --reload --port 8100
                </code>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
                <p className="text-sm font-semibold text-accent-300">Primary routes</p>
                <code className="mt-2 block text-sm text-white/88">/workspace/upload and /workspace/history</code>
              </div>
            </div>

            <div className="mt-8 flex flex-col gap-4 sm:flex-row">
              <button
                onClick={() => navigate("/workspace/upload")}
                className="rounded-2xl bg-accent-400 px-6 py-4 font-semibold text-ink-900 transition hover:bg-accent-300"
              >
                Open Workspace
              </button>
              <button
                onClick={() => navigate("/workspace/history")}
                className="rounded-2xl border border-white/15 px-6 py-4 text-center font-semibold text-white transition hover:bg-white/5"
              >
                Open History
              </button>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-black/5 bg-white/60 px-6 py-10 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 text-sm text-ink-600 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="font-display text-lg font-semibold text-ink-900">Video Summary Gor</p>
            <p className="mt-1">Transcript-first video intelligence for reports, notes, and review.</p>
          </div>
          <div className="text-left md:text-right">
            <p className="font-semibold uppercase tracking-[0.22em] text-primary-700">Powered by Lewis</p>
            <p className="mt-1">A clean-slate workspace with a sharper reporting workflow.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default LandingPage;
