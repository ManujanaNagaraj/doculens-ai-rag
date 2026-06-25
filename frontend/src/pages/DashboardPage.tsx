import { ArrowLeft, FileSearch } from "lucide-react";
import { ChatWorkspace } from "../components/chat/ChatWorkspace";
import { ThemeToggle } from "../components/common/ThemeToggle";
import { DocumentList } from "../components/documents/DocumentList";
import { UploadPanel } from "../components/upload/UploadPanel";
import { useDocuments } from "../hooks/useDocuments";
import { useHealth } from "../hooks/useHealth";

interface DashboardPageProps {
  onBackToLanding: () => void;
}

// Dashboard composes the document library, upload flow, and chat workspace.
export function DashboardPage({ onBackToLanding }: DashboardPageProps) {
  const documentState = useDocuments();
  const health = useHealth();

  return (
    <main className="min-h-screen bg-ink-50 text-ink-900 dark:bg-[#07111f] dark:text-white">
      <div className="flex min-h-screen flex-col lg:flex-row">
        <aside className="glass-panel z-10 flex w-full flex-col gap-5 border-x-0 border-t-0 p-4 lg:sticky lg:top-0 lg:h-screen lg:w-[360px] lg:border-y-0 lg:border-l-0">
          <div className="flex items-center justify-between">
            <button
              type="button"
              className="inline-flex items-center gap-3 rounded-xl text-left text-ink-900 transition hover:text-ocean-700 dark:text-white dark:hover:text-ocean-100"
              onClick={onBackToLanding}
            >
              <span className="grid h-10 w-10 place-items-center rounded-2xl bg-ocean-600 text-white">
                <FileSearch aria-hidden size={20} />
              </span>
              <span>
                <span className="block text-base font-semibold">DocuLens</span>
                <span className="block text-xs text-ink-500 dark:text-ink-200">Document workspace</span>
              </span>
            </button>
            <ThemeToggle />
          </div>

          <div
            className={`rounded-2xl border px-3 py-2 text-sm ${
              health.isError
                ? "border-red-200 bg-red-50 text-red-800 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-100"
                : "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/20 dark:text-emerald-100"
            }`}
            role="status"
          >
            {health.isError ? "Backend unavailable" : "Backend connected"}
          </div>

          <button type="button" className="secondary-button justify-start" onClick={onBackToLanding}>
            <ArrowLeft aria-hidden size={16} />
            Landing
          </button>

          <UploadPanel uploadMutation={documentState.uploadMutation} />
          <DocumentList
            documentsQuery={documentState.documentsQuery}
            deleteMutation={documentState.deleteMutation}
          />
        </aside>

        <section className="min-w-0 flex-1">
          <ChatWorkspace />
        </section>
      </div>
    </main>
  );
}
