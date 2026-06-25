import ReactMarkdown from "react-markdown";
import { Bot, UserRound } from "lucide-react";
import { LoadingDots } from "../common/LoadingDots";
import { SourceCard } from "./SourceCard";
import type { ChatMessage, SourceCitation } from "../../lib/types";

interface MessageBubbleProps {
  message: ChatMessage;
  onOpenSource: (source: SourceCitation) => void;
}

// Message bubble renders user text, markdown AI answers, loading states, and source citations.
export function MessageBubble({ message, onOpenSource }: MessageBubbleProps) {
  const isAssistant = message.role === "assistant";

  return (
    <article className={`flex gap-3 ${isAssistant ? "" : "justify-end"}`}>
      {isAssistant ? (
        <span className="mt-1 grid h-9 w-9 shrink-0 place-items-center rounded-2xl bg-ocean-600 text-white">
          <Bot aria-hidden size={18} />
        </span>
      ) : null}

      <div className={`max-w-[min(820px,100%)] ${isAssistant ? "w-full" : ""}`}>
        <div
          className={`rounded-3xl px-4 py-3 text-sm leading-6 shadow-sm ${
            isAssistant
              ? "border border-ink-100 bg-white text-ink-800 dark:border-white/10 dark:bg-white/5 dark:text-ink-100"
              : "bg-ink-900 text-white dark:bg-ocean-600"
          }`}
        >
          {message.content ? (
            isAssistant ? (
              <div className="prose prose-sm max-w-none prose-ink dark:prose-invert">
                <ReactMarkdown>{message.content}</ReactMarkdown>
              </div>
            ) : (
              <p className="whitespace-pre-wrap">{message.content}</p>
            )
          ) : (
            <LoadingDots />
          )}
          {message.status === "streaming" && message.content ? (
            <span className="ml-1 inline-block h-4 w-2 animate-soft-pulse rounded-sm bg-ocean-500 align-middle" />
          ) : null}
        </div>

        {isAssistant && message.sources?.length ? (
          <div className="mt-3 flex flex-wrap gap-2">
            {message.sources.map((source, index) => (
              <SourceCard
                key={`${source.source}-${source.page ?? source.slide ?? index}`}
                source={source}
                onOpen={onOpenSource}
              />
            ))}
          </div>
        ) : null}
      </div>

      {!isAssistant ? (
        <span className="mt-1 grid h-9 w-9 shrink-0 place-items-center rounded-2xl bg-ink-900 text-white dark:bg-white dark:text-ink-900">
          <UserRound aria-hidden size={18} />
        </span>
      ) : null}
    </article>
  );
}
