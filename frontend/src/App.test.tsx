import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { jsonResponse, review } from "./test/fixtures";

const certificate = {
  thread_id: review.thread_id,
  status: "APPROVED_AND_LOGGED",
  reviewer_name: "Remi",
  approved_email_body: "Dear vendor",
  approved_at: "2026-12-14T10:00:00Z",
  risk_count: 2,
  redaction_count: 3,
};

/** Queues one fake response per request. */
function stubApi(...responses: Response[]) {
  const fetchMock = vi.fn();
  responses.forEach((r) => fetchMock.mockResolvedValueOnce(r));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function loadSample() {
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole("button", { name: /load sample/i }));
  await screen.findByText(/3 sensitive entities masked/);
  return user;
}

const approveButton = () =>
  screen.getByRole("button", { name: /approve & finalize/i });

describe("App", () => {
  it("shows the findings for the sample contract", async () => {
    const fetchMock = stubApi(jsonResponse({ data: review }));

    await loadSample();

    expect(fetchMock.mock.calls[0]![0]).toContain("?use_demo=true");
    expect(screen.getByText("Risks (2)")).toBeInTheDocument();
    expect(screen.getByText("Not stated in contract")).toBeInTheDocument();
    expect(screen.getByLabelText("Negotiation email")).toHaveValue(
      "Dear vendor",
    );
  });

  it("pulses the quote when its risk card is clicked", async () => {
    stubApi(jsonResponse({ data: review }));
    const user = await loadSample();

    await user.click(screen.getByRole("button", { name: "Governing Law" }));

    const mark = document.querySelector("mark")!;
    expect(mark).toHaveTextContent("laws of the State of Delaware");
    await waitFor(() => expect(mark).toHaveAttribute("data-pulse"));
  });

  it("requires a reviewer name before approving", async () => {
    const fetchMock = stubApi(jsonResponse({ data: review }));
    const user = await loadSample();

    await user.click(approveButton());

    expect(screen.getByText("Enter your name to approve.")).toBeVisible();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("locks the review once approved", async () => {
    stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ data: certificate }),
    );
    const user = await loadSample();

    await user.type(screen.getByLabelText("Reviewer name"), "Remi");
    await user.click(approveButton());

    await screen.findByText("Audit approved and logged");
    expect(screen.getByLabelText("Negotiation email")).toHaveAttribute(
      "readonly",
    );
    expect(
      screen.queryByRole("button", { name: /approve/i }),
    ).not.toBeInTheDocument();
  });

  it("keeps the edited email when approval fails", async () => {
    stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ error: { message: "Internal server error." } }, 500),
    );
    const user = await loadSample();
    const email = screen.getByLabelText("Negotiation email");

    await user.type(email, " - edited");
    await user.type(screen.getByLabelText("Reviewer name"), "Remi");
    await user.click(approveButton());

    await screen.findByText("Internal server error.");
    expect(email).toHaveValue("Dear vendor - edited");
    expect(approveButton()).toBeEnabled();
  });

  const upload = (name: string) =>
    fireEvent.change(screen.getByLabelText(/upload pdf/i), {
      target: { files: [new File(["x"], name)] },
    });

  const openFromList = async (
    user: ReturnType<typeof userEvent.setup>,
    name: RegExp,
  ) => {
    await user.click(screen.getByRole("button", { name: /open review list/i }));
    await user.click(screen.getByRole("button", { name }));
  };

  it("hides the previous review while a new file is analysed", async () => {
    const fetchMock = stubApi(jsonResponse({ data: review }));
    await loadSample();
    fetchMock.mockReturnValueOnce(new Promise(() => {}));

    upload("next.pdf");

    expect(screen.getByText("Analysing: next.pdf")).toBeVisible();
    expect(screen.getByText("Risks (2)")).not.toBeVisible();
  });

  it("lists a rejected file and keeps the previous edits", async () => {
    const message = "The PDF is password protected. Remove the password.";
    stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ error: { message } }, 422),
    );
    const user = await loadSample();
    const email = screen.getByLabelText("Negotiation email");
    await user.type(email, " - edited");

    upload("locked.pdf");

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
    expect(email).not.toBeVisible();

    await openFromList(user, /^sample_vendor_contract/);

    expect(email).toBeVisible();
    expect(email).toHaveValue("Dear vendor - edited");
  });

  it("asks before removing a failed entry, then returns to the last review", async () => {
    stubApi(jsonResponse({ data: review }));
    const user = await loadSample();
    upload("contract.docx");

    await user.click(screen.getByRole("button", { name: "Remove from list" }));

    expect(screen.getByRole("alertdialog")).toHaveTextContent(
      "will be removed from this list",
    );
    // Cancelling keeps the failure on screen.
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Only PDF and TXT");

    await user.click(screen.getByRole("button", { name: "Remove from list" }));
    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(screen.getByText("Risks (2)")).toBeVisible();
  });

  it("marks an approved review in the list", async () => {
    stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ data: certificate }),
    );
    const user = await loadSample();
    await user.type(screen.getByLabelText("Reviewer name"), "Remi");
    await user.click(approveButton());
    await screen.findByText("Audit approved and logged");

    await user.click(screen.getByRole("button", { name: /open review list/i }));

    expect(
      screen.getByRole("button", { name: /^sample_vendor_contract/ }),
    ).toHaveTextContent("Approved");
  });

  it("rejects an unsupported file without calling the API", () => {
    const fetchMock = stubApi();
    render(<App />);

    // fireEvent skips the input's `accept` filter, as drag-and-drop would.
    upload("contract.docx");

    expect(screen.getByRole("alert")).toHaveTextContent("Only PDF and TXT");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  const openList = (user: ReturnType<typeof userEvent.setup>) =>
    user.click(screen.getByRole("button", { name: /open review list/i }));

  const row = () =>
    screen.getByRole("button", { name: /^sample_vendor_contract/ });

  const deleteButton = () =>
    screen.getByRole("button", { name: "Delete sample_vendor_contract.txt" });

  it("asks before deleting a review that is not approved", async () => {
    const fetchMock = stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ data: null }),
    );
    const user = await loadSample();
    await openList(user);

    await user.click(deleteButton());
    await user.click(screen.getByRole("button", { name: "Cancel" }));

    expect(row()).toBeInTheDocument();
    // Cancelling must not touch the server.
    expect(fetchMock).toHaveBeenCalledTimes(1);

    await user.click(deleteButton());
    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(screen.getByText("No contracts analysed yet.")).toBeInTheDocument();
    expect(screen.queryByText("Risks (2)")).not.toBeInTheDocument();
    // The server is told to forget the review too.
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[1]![0]).toContain(
      `/api/contracts/${review.thread_id}`,
    );
    expect(fetchMock.mock.calls[1]![1]).toMatchObject({ method: "DELETE" });
  });

  it("opens a modal when the monthly API quota is used up", async () => {
    stubApi(
      jsonResponse(
        { error: { message: "Quota used up.", code: "quota_exceeded" } },
        429,
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: /load sample/i }));

    const dialog = await screen.findByRole("alertdialog", {
      name: "Monthly API quota reached",
    });
    expect(dialog).toHaveTextContent("Quota used up.");
    await user.click(within(dialog).getByRole("button", { name: "OK" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("opens a modal when the daily analysis limit is reached", async () => {
    stubApi(
      jsonResponse(
        {
          error: {
            message: "Today's limit of 10 analyses has been reached.",
            code: "daily_limit_reached",
          },
        },
        429,
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: /load sample/i }));

    const dialog = await screen.findByRole("alertdialog", {
      name: "Daily analysis limit reached",
    });
    expect(dialog).toHaveTextContent("limit of 10 analyses");
  });

  it("does not open the quota modal for other failures", async () => {
    stubApi(
      jsonResponse(
        { error: { message: "Service is busy.", code: "service_busy" } },
        503,
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: /load sample/i }));

    expect(await screen.findByText("Service is busy.")).toBeInTheDocument();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("still clears the list when the server cannot delete", async () => {
    stubApi(jsonResponse({ data: review }), jsonResponse({}, 500));
    const user = await loadSample();
    await openList(user);

    await user.click(deleteButton());
    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(screen.getByText("No contracts analysed yet.")).toBeInTheDocument();
  });

  it("asks before deleting a failed entry, and deletes it on confirm", async () => {
    const fetchMock = stubApi();
    const user = userEvent.setup();
    render(<App />);
    upload("contract.docx");
    await openList(user);

    await user.click(
      screen.getByRole("button", { name: "Delete contract.docx" }),
    );

    expect(screen.getByRole("alertdialog")).toHaveTextContent(
      "will be removed from this list",
    );
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    expect(
      screen.getByRole("button", { name: "Delete contract.docx" }),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", { name: "Delete contract.docx" }),
    );
    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(screen.getByText("No contracts analysed yet.")).toBeInTheDocument();
    // A failed entry never reached the server, so there is nothing to delete.
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("asks before deleting an approved review too", async () => {
    const fetchMock = stubApi(
      jsonResponse({ data: review }),
      jsonResponse({ data: certificate }),
      jsonResponse({ data: null }),
    );
    const user = await loadSample();
    await user.type(screen.getByLabelText("Reviewer name"), "Remi");
    await user.click(approveButton());
    await screen.findByText("Audit approved and logged");
    await openList(user);

    await user.click(deleteButton());

    expect(screen.getByRole("alertdialog")).toHaveTextContent(
      "will be removed from this list",
    );
    // Nothing is deleted until the reviewer confirms.
    expect(fetchMock).toHaveBeenCalledTimes(2);

    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(screen.getByText("No contracts analysed yet.")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });
});
