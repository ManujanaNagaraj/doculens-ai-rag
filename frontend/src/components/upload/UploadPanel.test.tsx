import { QueryClient, QueryClientProvider, useMutation } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { UploadPanel } from "./UploadPanel";
import type { UploadedDocument } from "../../lib/types";

function UploadPanelHarness({ onUpload }: { onUpload: (file: File) => Promise<UploadedDocument> }) {
  const mutation = useMutation({
    mutationFn: ({ file }: { file: File; onProgress?: (progress: number) => void }) => onUpload(file),
  });

  return <UploadPanel uploadMutation={mutation} />;
}

function renderWithClient(ui: ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });

  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe("UploadPanel", () => {
  it("accepts supported files and triggers upload", async () => {
    const user = userEvent.setup();
    const onUpload = vi.fn(async (file: File) => ({
      id: "doc-1",
      fileName: file.name,
      documentType: "pdf" as const,
      status: "ready" as const,
    }));

    renderWithClient(<UploadPanelHarness onUpload={onUpload} />);
    const input = screen.getByLabelText(/choose document/i);

    await user.upload(input, new File(["content"], "guide.pdf", { type: "application/pdf" }));

    expect(onUpload).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/guide.pdf uploaded/i)).toBeInTheDocument();
  });

  it("shows a friendly error for unsupported files", async () => {
    const user = userEvent.setup({ applyAccept: false });
    const onUpload = vi.fn();

    renderWithClient(<UploadPanelHarness onUpload={onUpload} />);
    await user.upload(screen.getByLabelText(/choose document/i), new File(["bad"], "image.png"));

    expect(onUpload).not.toHaveBeenCalled();
    expect(screen.getByText(/use a pdf, docx, pptx, or txt file/i)).toBeInTheDocument();
  });
});
