const trimTrailingSlash = (value: string) => value.replace(/\/+$/, "");

// Environment helper keeps endpoint construction consistent across the app.
export const env = {
  apiBaseUrl: trimTrailingSlash(
    import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
  ),
  apiRootUrl: trimTrailingSlash(import.meta.env.VITE_API_ROOT_URL ?? "http://localhost:8000"),
};
