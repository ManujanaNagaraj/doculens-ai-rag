import { Send, SlidersHorizontal, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { ErrorState } from "../common/ErrorState";
import { MessageBubble } from "./MessageBubble";
import { SourceDrawer } from "../sources/SourceDrawer";
import { useChat } from "../../hooks/useChat";
import type { SourceCitation } from "../../lib/types";

interface QueryFormValues {
  query: string;
}

// Chat workspace provides ChatGPT-style question input, streaming answers, and citations.
export function ChatWorkspace() {
  const [topK, setTopK] = useState(5);
  const [selectedSource, setSelectedSource] = useState<SourceCitation | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const { messages, error, isStreaming, sendMessage, stopStreaming } = useChat();
  const {
    formState: { isValid },
    handleSubmit,
    register,
    reset,
    watch,
  } = useForm<QueryFormValues>({
    defaultValues: { query: "" },
    mode: "onChange",
  });
  const queryValue = watch("query");

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const onSubmit = handleSubmit(({ query }) => {
    reset();
    void sendMessage(query, topK);
  });

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-20 border-b border-ink-100 bg-ink-50/90 px-4 py-4 backdrop-blur dark:border-white/10 dark:bg-[#07111f]/90 sm:px-6">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Ask your documents</h1>
            <p className="text-sm text-ink-500 dark:text-ink-200">
              Retrieval-first answers with source citations.
            </p>
          </div>
          <label className="inline-flex items-center gap-2 rounded-2xl border border-ink-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-white/5">
            <SlidersHorizontal aria-hidden size={16} />
            <span>Top K</span>
            <input
              aria-label="Top K retrieved chunks"
              type="number"
              min={1}
              max={20}
              value={topK}
              onChange={(event) => setTopK(Number(event.target.value))}
              className="w-14 rounded-lg border border-ink-200 bg-transparent px-2 py-1 text-center dark:border-white/10"
            />
          </label>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-5 sm:px-6">
        {error ? (
          <div className="mb-4">
            <ErrorState title="Query failed" message={error} />
          </div>
        ) : null}

        <div className="flex-1 space-y-5 pb-32">
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} onOpenSource={setSelectedSource} />
          ))}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={onSubmit}
          className="sticky bottom-0 -mx-4 border-t border-ink-100 bg-ink-50/95 px-4 py-4 backdrop-blur dark:border-white/10 dark:bg-[#07111f]/95 sm:-mx-6 sm:px-6"
        >
          <div className="mx-auto flex max-w-5xl items-end gap-2 rounded-3xl border border-ink-200 bg-white p-2 shadow-panel dark:border-white/10 dark:bg-white/5">
            <label className="sr-only" htmlFor="query-input">
              Ask a question
            </label>
            <textarea
              id="query-input"
              {...register("query", { required: true, minLength: 2 })}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
              rows={1}
              placeholder="Ask about your uploaded documents..."
              className="max-h-40 min-h-12 flex-1 resize-none rounded-2xl border-0 bg-transparent px-3 py-3 text-sm text-ink-900 placeholder:text-ink-500 focus:outline-none dark:text-white"
            />
            {isStreaming ? (
              <button type="button" className="icon-button h-12 w-12" aria-label="Stop response" onClick={stopStreaming}>
                <Square aria-hidden size={17} />
              </button>
            ) : (
              <button
                type="submit"
                className="primary-button h-12 w-12 rounded-2xl p-0"
                aria-label="Send question"
                disabled={!isValid || !queryValue.trim()}
              >
                <Send aria-hidden size={18} />
              </button>
            )}
          </div>
        </form>
      </div>

      <SourceDrawer source={selectedSource} onClose={() => setSelectedSource(null)} />
    </div>
  );
}
