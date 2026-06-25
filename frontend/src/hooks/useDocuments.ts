import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { documentsApi } from "../api/documents";
import type { UploadedDocument } from "../lib/types";

// React Query document hooks keep upload, delete, loading, and cache updates consistent.
export function useDocuments() {
  const queryClient = useQueryClient();

  const documentsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: documentsApi.list,
    retry: 1,
  });

  const uploadMutation = useMutation({
    mutationFn: ({
      file,
      onProgress,
    }: {
      file: File;
      onProgress?: (progress: number) => void;
    }) => documentsApi.upload(file, onProgress),
    onSuccess: (document) => {
      queryClient.setQueryData<UploadedDocument[]>(["documents"], (current = []) => [
        document,
        ...current.filter((item) => item.id !== document.id),
      ]);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: documentsApi.remove,
    onSuccess: (_, documentId) => {
      queryClient.setQueryData<UploadedDocument[]>(["documents"], (current = []) =>
        current.filter((document) => document.id !== documentId),
      );
    },
  });

  return {
    documentsQuery,
    uploadMutation,
    deleteMutation,
  };
}
