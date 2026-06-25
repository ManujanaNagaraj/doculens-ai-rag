import type { UseMutationResult } from "@tanstack/react-query";
import { CheckCircle2, UploadCloud, XCircle } from "lucide-react";
import { useRef, useState } from "react";
import { getErrorMessage } from "../../api/client";
import type { UploadedDocument } from "../../lib/types";

const acceptedExtensions = [".pdf", ".docx", ".pptx", ".txt"];

interface UploadPanelProps {
  uploadMutation: UseMutationResult<
    UploadedDocument,
    Error,
    { file: File; onProgress?: (progress: number) => void }
  >;
}

// Upload panel provides drag and drop, progress feedback, and clear success/error states.
export function UploadPanel({ uploadMutation }: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [lastUploaded, setLastUploaded] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const uploadFile = (file?: File) => {
    if (!file) {
      return;
    }

    const isSupported = acceptedExtensions.some((extension) =>
      file.name.toLowerCase().endsWith(extension),
    );

    if (!isSupported) {
      setError("Use a PDF, DOCX, PPTX, or TXT file.");
      return;
    }

    setProgress(0);
    setError(null);
    setLastUploaded(null);

    uploadMutation.mutate(
      { file, onProgress: setProgress },
      {
        onSuccess: (document) => {
          setProgress(100);
          setLastUploaded(document.fileName);
        },
        onError: (uploadError) => {
          setError(getErrorMessage(uploadError));
        },
      },
    );
  };

  return (
    <section aria-labelledby="upload-heading" className="rounded-2xl border border-ink-100 bg-white p-4 dark:border-white/10 dark:bg-white/5">
      <div className="mb-3 flex items-center justify-between">
        <h2 id="upload-heading" className="text-sm font-semibold">
          Upload
        </h2>
        {uploadMutation.isSuccess && lastUploaded ? (
          <CheckCircle2 aria-label="Upload complete" className="h-5 w-5 text-emerald-600" />
        ) : null}
      </div>

      <button
        type="button"
        className={`flex w-full flex-col items-center justify-center rounded-2xl border border-dashed p-5 text-center transition ${
          isDragging
            ? "border-ocean-500 bg-ocean-50 text-ocean-700 dark:bg-ocean-500/10 dark:text-ocean-100"
            : "border-ink-200 bg-ink-50 text-ink-500 hover:border-ocean-400 dark:border-white/10 dark:bg-ink-900/50 dark:text-ink-200"
        }`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          uploadFile(event.dataTransfer.files[0]);
        }}
      >
        <UploadCloud aria-hidden size={28} />
        <span className="mt-3 text-sm font-semibold">Drag and drop or browse</span>
        <span className="mt-1 text-xs">PDF, DOCX, PPTX, TXT</span>
      </button>

      <input
        ref={inputRef}
        type="file"
        className="sr-only"
        accept={acceptedExtensions.join(",")}
        aria-label="Choose document to upload"
        onChange={(event) => uploadFile(event.target.files?.[0])}
      />

      {uploadMutation.isPending ? (
        <div className="mt-4" aria-live="polite">
          <div className="flex items-center justify-between text-xs text-ink-500 dark:text-ink-200">
            <span>Uploading</span>
            <span>{progress}%</span>
          </div>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-ink-100 dark:bg-white/10">
            <div
              className="h-full rounded-full bg-ocean-600 transition-all"
              style={{ width: `${Math.max(progress, 8)}%` }}
            />
          </div>
        </div>
      ) : null}

      {lastUploaded ? (
        <p className="mt-3 flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-200">
          <CheckCircle2 aria-hidden size={16} />
          {lastUploaded} uploaded
        </p>
      ) : null}

      {error ? (
        <p className="mt-3 flex items-center gap-2 text-sm text-red-700 dark:text-red-200">
          <XCircle aria-hidden size={16} />
          {error}
        </p>
      ) : null}
    </section>
  );
}
