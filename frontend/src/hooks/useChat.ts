import { useCallback, useRef, useState } from "react";
import { chatApi } from "../api/chat";
import { getErrorMessage } from "../api/client";
import type { ChatMessage, SourceCitation } from "../lib/types";

const createId = () => `${Date.now()}-${Math.random().toString(16).slice(2)}`;

// Local chat hook coordinates streaming, cancellation, and message state.
export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Upload documents, then ask a question. I will answer only from retrieved context and show the sources I used.",
      status: "complete",
    },
  ]);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const updateAssistant = useCallback((id: string, update: Partial<ChatMessage>) => {
    setMessages((current) =>
      current.map((message) => (message.id === id ? { ...message, ...update } : message)),
    );
  }, []);

  const sendMessage = useCallback(
    async (query: string, topK: number) => {
      const trimmedQuery = query.trim();
      if (!trimmedQuery) {
        return;
      }

      abortControllerRef.current?.abort();
      const controller = new AbortController();
      abortControllerRef.current = controller;
      setError(null);

      const userMessage: ChatMessage = {
        id: createId(),
        role: "user",
        content: trimmedQuery,
        status: "complete",
      };
      const assistantId = createId();
      const assistantMessage: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: "",
        status: "streaming",
        sources: [],
      };

      setMessages((current) => [...current, userMessage, assistantMessage]);

      try {
        let streamedContent = "";
        let streamedSources: SourceCitation[] = [];

        await chatApi.streamQuery(
          { query: trimmedQuery, top_k: topK },
          {
            signal: controller.signal,
            onToken: (token) => {
              streamedContent += token;
              updateAssistant(assistantId, {
                content: streamedContent,
                status: "streaming",
              });
            },
            onSources: (sources) => {
              streamedSources = sources;
              updateAssistant(assistantId, { sources });
            },
          },
        );

        updateAssistant(assistantId, {
          content:
            streamedContent ||
            "I could not find this information in the uploaded documents.",
          sources: streamedSources,
          status: "complete",
        });
      } catch (streamingError) {
        if (controller.signal.aborted) {
          updateAssistant(assistantId, {
            content: "Response stopped.",
            status: "complete",
          });
          return;
        }

        const message = getErrorMessage(streamingError);
        setError(message);
        updateAssistant(assistantId, {
          content: "I could not complete the query. Please try again.",
          status: "error",
        });
      }
    },
    [updateAssistant],
  );

  const stopStreaming = useCallback(() => {
    abortControllerRef.current?.abort();
  }, []);

  return {
    messages,
    error,
    isStreaming: messages.some((message) => message.status === "streaming"),
    sendMessage,
    stopStreaming,
  };
}
