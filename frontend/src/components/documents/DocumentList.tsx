import type { UseMutationResult, UseQueryResult } from "@tanstack/react-query";
import { File, Search, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { ErrorState } from "../common/ErrorState";
import type { UploadedDocument } from "../../lib/types";

interface DocumentListProps {
  documentsQuery: UseQueryResult<UploadedDocument[], Error>;
  deleteMutation: UseMutationResult<void, Error, string>;
}

// Document list supports quick search and delete actions for uploaded files.
export function DocumentList({ documentsQuery, deleteMutation }: DocumentListProps) {
  const [search, setSearch] = useState("");
  const documents = useMemo(() => documentsQuery.data ?? [], [documentsQuery.data]);

  const filteredDocuments = useMemo(
    () =>
      documents.filter((document) =>
        document.fileName.toLowerCase().includes(search.trim().toLowerCase()),
      ),
    [documents, search],
  );

  return (
    <section aria-labelledby="documents-heading" className="min-h-0 flex-1">
      <div className="mb-3 flex items-center justify-between">
        <h2 id="documents-heading" className="text-sm font-semibold">
          Uploaded Documents
        </h2>
        <span className="rounded-full bg-ink-100 px-2 py-1 text-xs text-ink-500 dark:bg-white/10 dark:text-ink-200">
          {documents.length}
        </span>
      </div>

      <label className="relative block">
        <span className="sr-only">Search documents</span>
        <Search aria-hidden className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-500" />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search documents"
          className="w-full rounded-xl border border-ink-200 bg-white py-2.5 pl-9 pr-3 text-sm text-ink-900 placeholder:text-ink-500 dark:border-white/10 dark:bg-white/5 dark:text-white"
        />
      </label>

      <div className="mt-3 max-h-[35vh] space-y-2 overflow-auto pr-1 lg:max-h-[calc(100vh-520px)]">
        {documentsQuery.isLoading ? (
          Array.from({ length: 3 }).map((_, index) => (
            <div key={index} className="h-16 animate-pulse rounded-2xl bg-ink-100 dark:bg-white/10" />
          ))
        ) : null}

        {documentsQuery.isError ? (
          <ErrorState
            title="Could not load documents"
            message="The backend document list is unavailable right now."
            actionLabel="Retry"
            onAction={() => void documentsQuery.refetch()}
          />
        ) : null}

        {!documentsQuery.isLoading && !documentsQuery.isError && filteredDocuments.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-ink-200 p-4 text-sm text-ink-500 dark:border-white/10 dark:text-ink-200">
            No documents match your search.
          </div>
        ) : null}

        {filteredDocuments.map((document) => (
          <article
            key={document.id}
            className="group flex items-center gap-3 rounded-2xl border border-ink-100 bg-white p-3 transition hover:border-ocean-200 dark:border-white/10 dark:bg-white/5"
          >
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-ocean-50 text-ocean-700 dark:bg-ocean-500/10 dark:text-ocean-100">
              <File aria-hidden size={18} />
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold">{document.fileName}</p>
              <p className="text-xs uppercase tracking-wide text-ink-500 dark:text-ink-200">
                {document.documentType}
              </p>
            </div>
            <button
              type="button"
              className="icon-button h-9 w-9 opacity-100 lg:opacity-0 lg:group-hover:opacity-100"
              aria-label={`Delete ${document.fileName}`}
              onClick={() => deleteMutation.mutate(document.id)}
            >
              <Trash2 aria-hidden size={16} />
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
