import { apiClient } from "./client";
import type { EvaluationMetrics } from "../lib/types";

// Evaluation API exposes the latest RAGAS metrics from the backend evaluation service.
export const evaluationApi = {
  async runLatest() {
    const { data } = await apiClient.post<EvaluationMetrics>("/evaluate");
    return data;
  },
};
