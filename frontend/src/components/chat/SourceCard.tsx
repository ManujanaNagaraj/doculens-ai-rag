import { FileSearch } from "lucide-react";
import type { SourceCitation } from "../../lib/types";

interface SourceCardProps {
  source: SourceCitation;
  onOpen: (source: SourceCitation) => void;
}

const sourceLocation = (source: SourceCitation) => {
  if (source.page) {
    return `Page ${source.page}`;
  }

  if (source.slide) {
    return `Slide ${source.slide}`;
  }

  return "Source context";
};

// Source card makes citations scannable and opens the full source drawer on demand.
export function SourceCard({ source, onOpen }: SourceCardProps) {
  return (
    <button
      type="button"
      className="flex min-w-[180px] max-w-full items-center gap-3 rounded-2xl border border-ink-200 bg-white p-3 text-left transition hover:border-ocean-400 hover:shadow-sm dark:border-white/10 dark:bg-white/5"
      onClick={() => onOpen(source)}
    >
      <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-ocean-50 text-ocean-700 dark:bg-ocean-500/10 dark:text-ocean-100">
        <FileSearch aria-hidden size={18} />
      </span>
      <span className="min-w-0">
        <span className="block truncate text-sm font-semibold">{source.source}</span>
        <span className="block text-xs text-ink-500 dark:text-ink-200">{sourceLocation(source)}</span>
      </span>
    </button>
  );
}
