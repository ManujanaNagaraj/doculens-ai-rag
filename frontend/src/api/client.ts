import axios from "axios";
import { env } from "../lib/env";

// Shared Axios client for JSON APIs under the backend versioned API prefix.
export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: 30_000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Uploads use multipart form data, so they intentionally omit the JSON header.
export const uploadClient = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: 120_000,
});

export const healthClient = axios.create({
  baseURL: env.apiRootUrl,
  timeout: 10_000,
});

export const getErrorMessage = (error: unknown) => {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail ?? error.message;
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "Something went wrong. Please try again.";
};
