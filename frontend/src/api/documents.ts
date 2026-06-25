import type { AxiosProgressEvent } from "axios";
import { apiClient, uploadClient } from "./client";
import type { UploadedDocument } from "../lib/types";

interface UploadResponse {
  document?: UploadedDocument;
  id?: string;
  filename?: string;
  file_name?: string;
  document_type?: string;
}

const inferDocumentType = (fileName: string) =>
  fileName.split(".").pop()?.toLowerCase() ?? "txt";

// Document APIs encapsulate backend endpoint details for uploads and document management.
export const documentsApi = {
  async list() {
    const { data } = await apiClient.get<UploadedDocument[]>("/documents");
    return data;
  },

  async upload(file: File, onProgress?: (progress: number) => void) {
    const formData = new FormData();
    formData.append("file", file);

    const { data } = await uploadClient.post<UploadResponse>("/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (event: AxiosProgressEvent) => {
        if (!event.total || !onProgress) {
          return;
        }

        onProgress(Math.round((event.loaded / event.total) * 100));
      },
    });

    return (
      data.document ?? {
        id: data.id ?? `${file.name}-${file.lastModified}`,
        fileName: data.filename ?? data.file_name ?? file.name,
        documentType: (data.document_type ?? inferDocumentType(file.name)) as UploadedDocument["documentType"],
        sizeBytes: file.size,
        uploadedAt: new Date().toISOString(),
        status: "ready" as const,
      }
    );
  },

  async remove(documentId: string) {
    await apiClient.delete(`/documents/${documentId}`);
  },
};
