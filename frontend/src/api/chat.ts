import { apiClient } from "./client";
import { env } from "../lib/env";
import type { QueryRequest, QueryResponse, SourceCitation } from "../lib/types";

// Query APIs support both standard JSON responses and token streaming responses.
export const chatApi = {
  async query(request: QueryRequest) {
    const { data } = await apiClient.post<QueryResponse>("/query", request);
    return data;
  },

  async streamQuery(
    request: QueryRequest,
    handlers: {
      onToken: (token: string) => void;
      onSources?: (sources: SourceCitation[]) => void;
      signal?: AbortSignal;
    },
  ) {
    const response = await fetch(`${env.apiBaseUrl}/query/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
      signal: handlers.signal,
    });

    if (!response.ok || !response.body) {
      throw new Error(`Streaming request failed with status ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let bufferedSources = "";
    let readingSources = false;

    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        break;
      }

      const text = decoder.decode(value, { stream: true });
      const marker = "__SOURCES__";

      if (text.includes(marker)) {
        const [answerPart, sourcesPart] = text.split(marker);
        if (answerPart) {
          handlers.onToken(answerPart);
        }
        readingSources = true;
        bufferedSources += sourcesPart ?? "";
        continue;
      }

      if (readingSources) {
        bufferedSources += text;
      } else {
        handlers.onToken(text);
      }
    }

    if (bufferedSources && handlers.onSources) {
      try {
        handlers.onSources(JSON.parse(bufferedSources) as SourceCitation[]);
      } catch {
        handlers.onSources([]);
      }
    }
  },
};
