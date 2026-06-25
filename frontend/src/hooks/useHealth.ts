import { useQuery } from "@tanstack/react-query";
import { healthApi } from "../api/health";

// Health hook lets the UI show a clear backend availability state.
export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: healthApi.check,
    retry: 1,
    refetchInterval: 60_000,
  });
}
