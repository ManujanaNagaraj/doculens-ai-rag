import { ArrowRight, FileSearch, MessageSquareText, UploadCloud } from "lucide-react";
import { ThemeToggle } from "../components/common/ThemeToggle";

interface LandingPageProps {
  onOpenDashboard: () => void;
}

// Landing page introduces DocuLens and routes users directly into upload or chat workflows.
export function LandingPage({ onOpenDashboard }: LandingPageProps) {
  return (
    <main className="min-h-screen overflow-hidden bg-ink-50 text-ink-900 dark:bg-[#07111f] dark:text-white">
      <header className="mx-auto flex w-full max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
        <div className="flex items-center gap-3">
          <span className="grid h-10 w-10 place-items-center rounded-2xl bg-ocean-600 text-white shadow-glow">
            <FileSearch aria-hidden size={21} />
          </span>
          <span className="text-lg font-semibold tracking-tight">DocuLens</span>
        </div>
        <ThemeToggle />
      </header>

      <section className="mx-auto grid min-h-[calc(100vh-88px)] w-full max-w-7xl items-center gap-10 px-5 pb-12 pt-8 sm:px-8 lg:grid-cols-[1.02fr_0.98fr]">
        <div className="max-w-3xl animate-fade-up">
          <p className="mb-4 inline-flex rounded-full border border-ocean-100 bg-ocean-50 px-3 py-1 text-sm font-medium text-ocean-700 dark:border-ocean-500/30 dark:bg-ocean-500/10 dark:text-ocean-100">
            Hybrid retrieval, grounded answers, cited sources
          </p>
          <h1 className="text-5xl font-semibold tracking-tight text-ink-900 dark:text-white sm:text-6xl lg:text-7xl">
            DocuLens
          </h1>
          <p className="mt-5 max-w-2xl text-xl leading-8 text-ink-500 dark:text-ink-200">
            AI-powered Document Intelligence for PDFs, decks, Word docs, and notes.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <button type="button" className="primary-button px-5 py-3" onClick={onOpenDashboard}>
              <UploadCloud aria-hidden size={18} />
              Upload Documents
            </button>
            <button type="button" className="secondary-button px-5 py-3" onClick={onOpenDashboard}>
              <MessageSquareText aria-hidden size={18} />
              Start Chatting
              <ArrowRight aria-hidden size={16} />
            </button>
          </div>
        </div>

        <div className="glass-panel relative overflow-hidden rounded-[2rem] p-4 dark:shadow-none">
          <div className="rounded-[1.5rem] border border-ink-100 bg-white p-4 dark:border-white/10 dark:bg-white/5">
            <div className="flex items-center justify-between border-b border-ink-100 pb-4 dark:border-white/10">
              <div>
                <p className="text-sm font-semibold">Research workspace</p>
                <p className="text-xs text-ink-500 dark:text-ink-200">Sources ready for grounded Q&A</p>
              </div>
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-200">
                Live
              </span>
            </div>
            <div className="mt-5 space-y-3">
              {["AI_Book.pdf", "Lecture_Notes.pptx", "Policy_Memo.docx"].map((name, index) => (
                <div
                  key={name}
                  className="flex items-center gap-3 rounded-2xl border border-ink-100 bg-ink-50 p-3 dark:border-white/10 dark:bg-ink-900/60"
                >
                  <span className="grid h-10 w-10 place-items-center rounded-xl bg-white text-ocean-700 dark:bg-white/10 dark:text-ocean-100">
                    <FileSearch aria-hidden size={18} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-semibold">{name}</p>
                    <p className="text-xs text-ink-500 dark:text-ink-200">
                      {index + 4} retrieved passages indexed
                    </p>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 rounded-2xl bg-ink-900 p-4 text-white dark:bg-black/40">
              <p className="text-sm font-semibold">What does the deck say about model risk?</p>
              <p className="mt-3 text-sm leading-6 text-ink-200">
                The documents identify model drift, weak monitoring, and missing evaluation
                baselines as primary risk areas.
              </p>
              <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-3 text-xs text-ink-200">
                Source: Lecture_Notes.pptx, Slide 5
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
