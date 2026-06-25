import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import type { SourceCitation } from "../../lib/types";

interface SourceDrawerProps {
  source: SourceCitation | null;
  onClose: () => void;
}

// Source drawer shows the citation details and retrieved chunk metadata for grounding review.
export function SourceDrawer({ source, onClose }: SourceDrawerProps) {
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!source) {
      return;
    }

    closeButtonRef.current?.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, source]);

  if (!source) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="Source details">
      <button
        type="button"
        className="absolute inset-0 bg-ink-900/40"
        aria-label="Close source drawer"
        onClick={onClose}
      />
      <aside className="absolute right-0 top-0 flex h-full w-full max-w-xl flex-col bg-white shadow-2xl dark:bg-ink-900">
        <header className="flex items-center justify-between border-b border-ink-100 p-5 dark:border-white/10">
          <div className="min-w-0">
            <p className="truncate text-base font-semibold">{source.source}</p>
            <p className="text-sm text-ink-500 dark:text-ink-200">
              {source.page ? `Page ${source.page}` : source.slide ? `Slide ${source.slide}` : "Retrieved source"}
            </p>
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            className="icon-button"
            aria-label="Close source drawer"
            onClick={onClose}
          >
            <X aria-hidden size={18} />
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-auto p-5">
          <section>
            <h2 className="text-sm font-semibold">Chunk text</h2>
            <p className="mt-3 whitespace-pre-wrap rounded-2xl border border-ink-100 bg-ink-50 p-4 text-sm leading-6 text-ink-700 dark:border-white/10 dark:bg-white/5 dark:text-ink-100">
              {source.chunkText || "Chunk text was not included in this response."}
            </p>
          </section>

          <section className="mt-6">
            <h2 className="text-sm font-semibold">Metadata</h2>
            <dl className="mt-3 grid gap-3 text-sm">
              <div className="rounded-xl border border-ink-100 p-3 dark:border-white/10">
                <dt className="text-xs uppercase tracking-wide text-ink-500 dark:text-ink-200">Source</dt>
                <dd className="mt-1 break-words font-medium">{source.source}</dd>
              </div>
              {source.page ? (
                <div className="rounded-xl border border-ink-100 p-3 dark:border-white/10">
                  <dt className="text-xs uppercase tracking-wide text-ink-500 dark:text-ink-200">Page</dt>
                  <dd className="mt-1 font-medium">{source.page}</dd>
                </div>
              ) : null}
              {source.slide ? (
                <div className="rounded-xl border border-ink-100 p-3 dark:border-white/10">
                  <dt className="text-xs uppercase tracking-wide text-ink-500 dark:text-ink-200">Slide</dt>
                  <dd className="mt-1 font-medium">{source.slide}</dd>
                </div>
              ) : null}
            </dl>
            {source.metadata ? (
              <pre className="mt-3 overflow-auto rounded-2xl bg-ink-900 p-4 text-xs text-ink-100">
                {JSON.stringify(source.metadata, null, 2)}
              </pre>
            ) : null}
          </section>
        </div>
      </aside>
    </div>
  );
}
