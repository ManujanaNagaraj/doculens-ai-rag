import { AlertTriangle, RefreshCw } from "lucide-react";

interface ErrorStateProps {
  title: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

// Reusable friendly error state for backend, upload, query, and timeout failures.
export function ErrorState({ title, message, actionLabel, onAction }: ErrorStateProps) {
  return (
    <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-red-950 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-100">
      <div className="flex items-start gap-3">
        <AlertTriangle aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">{title}</p>
          <p className="mt-1 text-sm text-red-800 dark:text-red-200">{message}</p>
          {actionLabel && onAction ? (
            <button type="button" className="mt-3 secondary-button !bg-white/70" onClick={onAction}>
              <RefreshCw aria-hidden size={16} />
              {actionLabel}
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
