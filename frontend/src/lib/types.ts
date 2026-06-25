export type DocumentKind = "pdf" | "docx" | "pptx" | "txt";

export interface UploadedDocument {
  id: string;
  fileName: string;
  documentType: DocumentKind;
  sizeBytes?: number;
  uploadedAt?: string;
  status?: "ready" | "processing" | "failed";
}

export interface SourceCitation {
  source: string;
  page?: number | null;
  slide?: number | null;
  chunkText?: string | null;
  metadata?: Record<string, unknown>;
}

export interface QueryRequest {
  query: string;
  top_k: number;
}

export interface QueryResponse {
  answer: string;
  sources: SourceCitation[];
}

export interface EvaluationMetrics {
  faithfulness: number;
  context_precision: number;
  context_recall: number;
  answer_relevancy: number;
}

export type ChatRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  sources?: SourceCitation[];
  status?: "streaming" | "complete" | "error";
}
