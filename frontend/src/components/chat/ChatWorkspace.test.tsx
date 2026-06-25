import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChatWorkspace } from "./ChatWorkspace";
import { chatApi } from "../../api/chat";

vi.mock("../../api/chat", () => ({
  chatApi: {
    streamQuery: vi.fn(),
  },
}));

describe("ChatWorkspace", () => {
  it("submits a question and renders streamed answer text", async () => {
    const user = userEvent.setup();
    vi.mocked(chatApi.streamQuery).mockImplementation(async (_request, handlers) => {
      handlers.onToken("Machine learning learns from data.");
      handlers.onSources?.([{ source: "AI_Book.pdf", page: 18 }]);
    });

    render(<ChatWorkspace />);

    await user.type(screen.getByLabelText(/ask a question/i), "What is machine learning?");
    await user.click(screen.getByRole("button", { name: /send question/i }));

    await waitFor(() => {
      expect(screen.getByText(/machine learning learns from data/i)).toBeInTheDocument();
    });
    expect(screen.getByText("AI_Book.pdf")).toBeInTheDocument();
    expect(chatApi.streamQuery).toHaveBeenCalledWith(
      { query: "What is machine learning?", top_k: 5 },
      expect.objectContaining({
        onToken: expect.any(Function),
        onSources: expect.any(Function),
      }),
    );
  });
});
