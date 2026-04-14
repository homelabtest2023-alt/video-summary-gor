import Header from "../components/Header";

function WorkspaceShell({ currentView, currentTask, onNavigate, onBackToUpload, onBackToProcessing, children }) {
  return (
    <div className="min-h-screen bg-gradient-hero flex flex-col">
      <Header
        currentView={currentView}
        onNavigate={onNavigate}
        onBackToUpload={onBackToUpload}
        currentTask={currentTask}
        onBackToProcessing={onBackToProcessing}
      />

      <main className="container mx-auto max-w-7xl flex-grow px-4 py-8">{children}</main>

      <footer className="mt-auto border-t border-black/5 bg-white/60 py-8 backdrop-blur-xl">
        <div className="text-center text-sm text-ink-600">
          <p className="font-display text-lg font-semibold text-ink-900">Video Summary Gor</p>
          <p className="mt-2">Transcript-first video intelligence with screenshot-backed reports.</p>
          <p className="mt-2 text-xs font-semibold uppercase tracking-[0.24em] text-primary-700">
            Powered by Lewis
          </p>
        </div>
      </footer>
    </div>
  );
}

export default WorkspaceShell;
