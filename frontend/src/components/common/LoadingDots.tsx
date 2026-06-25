// Typing indicator used while DocuLens is waiting for streamed tokens.
export function LoadingDots() {
  return (
    <span className="inline-flex items-center gap-1" aria-label="Loading response">
      <span className="h-2 w-2 animate-soft-pulse rounded-full bg-ocean-500" />
      <span className="h-2 w-2 animate-soft-pulse rounded-full bg-ocean-500 [animation-delay:150ms]" />
      <span className="h-2 w-2 animate-soft-pulse rounded-full bg-ocean-500 [animation-delay:300ms]" />
    </span>
  );
}
