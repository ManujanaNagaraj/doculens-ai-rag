import { healthClient } from "./client";

export interface HealthResponse {
  status: string;
  service: string;
}

// Health API powers friendly backend availability states in the UI.
export const healthApi = {
  async check() {
    const { data } = await healthClient.get<HealthResponse>("/health");
    return data;
  },
};
