import { describe, expect, it } from "vitest";
import { apiClient, healthClient } from "./client";

describe("api clients", () => {
  it("uses the versioned backend API base URL", () => {
    expect(apiClient.defaults.baseURL).toContain("/api/v1");
  });

  it("keeps health checks on the backend root URL", () => {
    expect(healthClient.defaults.baseURL).toBe("http://localhost:8000");
  });
});
