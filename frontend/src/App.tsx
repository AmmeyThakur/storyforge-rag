
import MemoryDashboard from "./compnents/MemoryDashboard";
import "./App.css";
import { useEffect, useState } from "react";

// ==========================================
// TYPES
// ==========================================

type Contradiction = {
  category: string;
  description: string;
  historical_evidence: string;
  draft_evidence: string;
  suggested_fix: string;
};

type ConsistencyReport = {
  status: string;
  contradictions: Contradiction[];
};

type ChapterResponse = {
  generated_chapter?: string;
  chapter?: string;
  consistency_report?: ConsistencyReport;
  job_id?: string;
  status?: string;
  message?: string;
  detail?: string;
};

type Manuscript = {
  manuscript_id: string;
  filename: string;
  chapters: number;
  next_chapter: number;
  chunks?: number;
  status: string;
};

// ==========================================
// ENVIRONMENT CONFIGURATION
// ==========================================

const API_URL = (
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const DEMO_MODE =
  import.meta.env.VITE_DEMO_MODE === "true";

// ==========================================
// APPLICATION
// ==========================================

function App() {

  // Manuscript library states

  const [manuscripts, setManuscripts] =
    useState<Manuscript[]>([]);

  const [libraryLoading, setLibraryLoading] =
    useState(false);

  const [libraryError, setLibraryError] =
    useState("");

  // Chapter settings states

  const [manuscriptId, setManuscriptId] =
    useState("sample_story");

  const [chapterNumber, setChapterNumber] =
    useState(4);

  const [instructions, setInstructions] =
    useState(
      "Write Chapter 4 where Alex confronts Sarah about the secret letter."
    );

  // Generation states

  const [generationStatus, setGenerationStatus] =
    useState("");

  const [chapter, setChapter] =
    useState("");

  const [report, setReport] =
    useState<ConsistencyReport | null>(null);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  // Upload states

  const [selectedFile, setSelectedFile] =
    useState<File | null>(null);

  const [uploading, setUploading] =
    useState(false);

  const [uploadMessage, setUploadMessage] =
    useState("");

  // Output action states

  const [copyMessage, setCopyMessage] =
    useState("");

  // ==========================================
  // FETCH MANUSCRIPTS
  // ==========================================

  async function fetchManuscripts() {
    setLibraryLoading(true);
    setLibraryError("");

    try {
      const response = await fetch(
        `${API_URL}/manuscripts`,
        { cache: "no-store" }
      );

      if (!response.ok) {
        throw new Error("Unable to load manuscripts.");
      }

      const data = await response.json();

      setManuscripts(data.manuscripts ?? []);

    } catch (err) {
      setLibraryError(
        err instanceof Error
          ? err.message
          : "Library loading failed."
      );

    } finally {
      setLibraryLoading(false);
    }
  }

  useEffect(() => {
    void fetchManuscripts();
  }, []);

  // ==========================================
  // UPLOAD MANUSCRIPT
  // ==========================================

  async function uploadManuscript() {
    if (DEMO_MODE || loading || uploading) {
      return;
    }

    if (!selectedFile) {
      setUploadMessage(
        "Please select a .txt manuscript."
      );
      return;
    }

    setUploading(true);
    setUploadMessage("");

    try {
      const formData = new FormData();

      formData.append("file", selectedFile);

      const response = await fetch(
        `${API_URL}/upload-manuscript`,
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Manuscript upload failed."
        );
      }

      // Select the newly uploaded manuscript.

      setManuscriptId(data.manuscript_id);

      setChapterNumber(
        data.next_chapter ?? data.chapters + 1
      );

      setChapter("");
      setReport(null);
      setError("");
      setCopyMessage("");

      setUploadMessage(
        `Uploaded successfully! ${data.chapters} chapters ` +
        `and ${data.chunks} chunks indexed.`
      );

      setSelectedFile(null);

      // Refresh the library after a successful upload.

      await fetchManuscripts();

    } catch (err) {
      setUploadMessage(
        err instanceof Error
          ? err.message
          : "Upload failed."
      );

    } finally {
      setUploading(false);
    }
  }

  // ==========================================
  // POLL BACKGROUND GENERATION JOB
  // ==========================================

  async function pollGenerationJob(
    jobId: string
  ): Promise<ChapterResponse> {

    const deadline =
      Date.now() + 15 * 60 * 1000;

    while (Date.now() < deadline) {

      // Wait three seconds between requests.

      await new Promise<void>((resolve) =>
        setTimeout(resolve, 3000)
      );

      const response = await fetch(
        `${API_URL}/jobs/${encodeURIComponent(jobId)}`,
        {
          cache: "no-store"
        }
      );

      const data: ChapterResponse =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to check generation status."
        );
      }

      setGenerationStatus(
        data.message || "Processing..."
      );

      if (data.status === "completed") {
        return data;
      }

      if (data.status === "failed") {
        throw new Error(
          data.message ||
          "Chapter generation failed."
        );
      }
    }

    throw new Error(
      "Generation is taking longer than expected. " +
      "Please try again later."
    );
  }

  // ==========================================
  // GENERATE CHAPTER
  // ==========================================

  async function generateChapter() {

    if (loading || uploading) {
      return;
    }

    // Validate chapter settings.

    if (!manuscriptId.trim() || !instructions.trim()) {
      setError(
        "Enter a manuscript ID and chapter instructions."
      );
      return;
    }

    if (
      !Number.isInteger(chapterNumber) ||
      chapterNumber < 1
    ) {
      setError("Enter a valid chapter number.");
      return;
    }

    if (
      DEMO_MODE &&
      instructions.trim().length > 1000
    ) {
      setError(
        "Demo instructions must not exceed 1000 characters."
      );
      return;
    }

    // Reset the previous generation.

    setLoading(true);
    setError("");
    setChapter("");
    setReport(null);
    setCopyMessage("");

    setGenerationStatus(
      "Preparing chapter generation..."
    );

    try {

      const response = await fetch(
        `${API_URL}/generate-chapter`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({
            manuscript_id: manuscriptId.trim(),
            chapter_number: chapterNumber,
            chapter_instructions: instructions.trim(),
            top_k: 5
          })
        }
      );

      let data: ChapterResponse =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : `Request failed: ${response.status}`
        );
      }

      // Public demo uses asynchronous generation.
      // The local application returns the chapter directly.

      if (DEMO_MODE) {

        if (!data.job_id) {
          throw new Error(
            "No generation job ID received."
          );
        }

        data = await pollGenerationJob(
          data.job_id
        );
      }

      // Retrieve the completed chapter.

      const generatedText =
        data.generated_chapter ?? data.chapter;

      if (
        typeof generatedText !== "string" ||
        !generatedText.trim()
      ) {
        throw new Error(
          "The API returned an empty or invalid chapter."
        );
      }

      setChapter(generatedText);

      setReport(
        data.consistency_report ?? null
      );

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );

    } finally {
      setGenerationStatus("");
      setLoading(false);
    }
  }

  // ==========================================
  // COPY CHAPTER
  // ==========================================

  async function copyChapter() {
    if (!chapter.trim()) {
      return;
    }

    try {
      await navigator.clipboard.writeText(chapter);

      setCopyMessage(
        "Chapter copied to clipboard."
      );

    } catch {
      setCopyMessage(
        "Unable to copy chapter. Please copy it manually."
      );
    }
  }

  // ==========================================
  // DOWNLOAD CHAPTER
  // ==========================================

  function downloadChapter() {
    if (!chapter.trim()) {
      return;
    }

    const blob = new Blob(
      [chapter],
      {
        type: "text/plain;charset=utf-8"
      }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    const safeId = manuscriptId.replace(
      /[^a-zA-Z0-9_-]/g,
      "_"
    );

    link.href = url;

    link.download =
      `${safeId}_chapter_${chapterNumber}.txt`;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 1000);
  }

  // ==========================================
  // USER INTERFACE
  // ==========================================

  return (

    <div className="app-shell">

      {/* APPLICATION HEADER */}

      <header className="header">

        <div>
          <span className="eyebrow">
            AI WRITING WORKSPACE
          </span>

          <h1>StoryForge RAG</h1>

          <p>
            Write new chapters without losing
            your story's history.
          </p>
        </div>

        <span className="local-badge">
          Local AI
        </span>

      </header>

      {/* PUBLIC DEMO BANNER */}

      {DEMO_MODE && (

        <div className="demo-banner">

          <strong>
            StoryForge — Public Demo
          </strong>

          <p>
            Explore AI-powered chapter generation
            using our sample manuscript.
            Manuscript uploads and memory editing
            are available in the full application.
          </p>

          <p>
            Generation uses a locally hosted AI model
            and may take several minutes.
          </p>

        </div>

      )}

      {/* MANUSCRIPT UPLOAD */}

      {!DEMO_MODE && (

        <section className="upload-panel">

          <div>

            <h2>Upload manuscript</h2>

            <p className="muted">
              Upload an existing story to build its
              searchable memory. Supports UTF-8 .txt
              files with numbered chapter headings.
            </p>

          </div>

          <div className="upload-controls">

            <input
              type="file"
              accept=".txt,text/plain"
              aria-label="Select manuscript"
              disabled={uploading || loading}
              onChange={(e) => {
                setSelectedFile(
                  e.target.files?.[0] ?? null
                );
                setUploadMessage("");
              }}
            />

            <button
              type="button"
              onClick={uploadManuscript}
              disabled={
                uploading ||
                loading ||
                !selectedFile
              }
            >
              {uploading
                ? "Processing..."
                : "Upload manuscript"}
            </button>

          </div>

          {uploadMessage && (

            <p
              className="upload-message"
              role="status"
            >
              {uploadMessage}
            </p>

          )}

        </section>

      )}

      {/* MANUSCRIPT LIBRARY */}

      <section className="library-panel">

        <div className="library-heading">

          <div>

            <h2>
              {DEMO_MODE
                ? "Demo Manuscript"
                : "My Manuscripts"}
            </h2>

            <p className="muted">
              {DEMO_MODE
                ? "Continue the sample story using AI."
                : "Select a manuscript to continue writing."}
            </p>

          </div>

          <button
            type="button"
            className="secondary-button"
            onClick={fetchManuscripts}
            disabled={libraryLoading || uploading}
          >
            {libraryLoading
              ? "Loading..."
              : "Refresh"}
          </button>

        </div>

        {libraryError && (

          <p
            className="error"
            role="alert"
          >
            {libraryError}
          </p>

        )}

        {libraryLoading && manuscripts.length === 0 && (

          <p className="muted" role="status">
            Loading manuscripts...
          </p>

        )}

        {manuscripts.length === 0 &&
          !libraryLoading &&
          !libraryError && (

          <p className="muted">

            {DEMO_MODE
              ? "The demo manuscript is currently unavailable."
              : "No manuscripts found. Upload your first story above."}

          </p>

        )}

        <div className="manuscript-grid">

          {manuscripts.map((manuscript) => (

            <button
              key={manuscript.manuscript_id}
              type="button"

              className={
                "manuscript-card " +
                (
                  manuscriptId === manuscript.manuscript_id
                    ? "selected"
                    : ""
                )
              }

              onClick={() => {

                if (
                  manuscriptId === manuscript.manuscript_id &&
                  chapterNumber === manuscript.next_chapter
                ) {
                  return;
                }

                setManuscriptId(
                  manuscript.manuscript_id
                );

                setChapterNumber(
                  manuscript.next_chapter
                );

                setChapter("");
                setReport(null);
                setError("");
                setCopyMessage("");
              }}

              disabled={
                loading ||
                uploading ||
                manuscript.status !== "ready"
              }
            >

              <span className="manuscript-icon">
                📖
              </span>

              <strong>
                {manuscript.filename}
              </strong>

              <span className="manuscript-details">

                {manuscript.chapters} chapters

                {!DEMO_MODE &&
                  typeof manuscript.chunks === "number" &&
                  ` · ${manuscript.chunks} chunks`}

              </span>

              <span className="manuscript-status">

                {manuscript.status === "ready"
                  ? `Next: Chapter ${manuscript.next_chapter}`
                  : "Not indexed"}

              </span>

            </button>

          ))}

        </div>

      </section>

      {/* MAIN WRITING WORKSPACE */}

      <main className="workspace">

        {/* CHAPTER SETTINGS */}

        <section className="panel">

          <h2>Chapter settings</h2>

          <p className="muted">
            Select your manuscript and describe
            what happens next.
          </p>

          <label htmlFor="manuscript">
            Manuscript ID
          </label>

          <input
            id="manuscript"
            value={manuscriptId}

            disabled={
              DEMO_MODE || loading || uploading
            }

            onChange={(e) => {
              setManuscriptId(e.target.value);
              setChapter("");
              setReport(null);
              setCopyMessage("");
            }}
          />

          <label htmlFor="chapter-number">
            Chapter number
          </label>

          <input
            id="chapter-number"
            type="number"
            min="1"
            value={chapterNumber}

            disabled={
              DEMO_MODE || loading || uploading
            }

            onChange={(e) => {
              setChapterNumber(
                Number(e.target.value)
              );
              setChapter("");
              setReport(null);
              setCopyMessage("");
            }}
          />

          <label htmlFor="instructions">
            Writing instructions
          </label>

          <textarea
            id="instructions"
            rows={8}
            value={instructions}

            disabled={loading || uploading}

            maxLength={
              DEMO_MODE ? 1000 : undefined
            }

            onChange={(e) =>
              setInstructions(e.target.value)
            }

            placeholder={
              "Describe what should happen in this chapter..."
            }
          />

          {DEMO_MODE && (

            <small className="muted instruction-count">

              {instructions.length}/1000 characters

            </small>

          )}

          {/* GENERATE CHAPTER BUTTON */}

          <button
            type="button"
            onClick={generateChapter}

            disabled={
              loading ||
              uploading ||
              !instructions.trim() ||
              !manuscriptId.trim()
            }
          >

            {loading
              ? "Generating..."
              : "Generate Chapter"}

          </button>

          {/* ERROR MESSAGE */}

          {error && (

            <p
              className="error"
              role="alert"
            >
              {error}
            </p>

          )}

        </section>

        {/* CHAPTER OUTPUT PANEL */}

        <section
          className="panel output-panel"
          aria-busy={loading}
        >

          <div className="section-heading">

            <h2>Chapter draft</h2>

            {chapter && !loading && (

              <div className="output-actions">

                <button
                  type="button"
                  className="secondary-button"
                  onClick={copyChapter}
                  disabled={!chapter.trim()}
                >
                  Copy
                </button>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={downloadChapter}
                  disabled={!chapter.trim()}
                >
                  Download
                </button>

              </div>

            )}

          </div>

          {/* COPY CONFIRMATION */}

          {copyMessage && (

            <p
              className="muted"
              role="status"
            >
              {copyMessage}
            </p>

          )}

          {/* GENERATION LOADING STATE */}

          {loading ? (

            <div
              className="generation-status"
              role="status"
              aria-live="polite"
            >

              <div
                className="generation-spinner"
                aria-hidden="true"
              />

              <h3>
                {generationStatus ||
                  "Generating chapter..."}
              </h3>

              <p className="muted">
                Please keep this page open.
              </p>

              <small>
                Local AI processing may take
                several minutes.
              </small>

            </div>

          ) : chapter ? (

            /* GENERATED CHAPTER EDITOR */

            <textarea
              className="chapter-editor"
              aria-label="Generated chapter draft"
              value={chapter}

              onChange={(e) => {
                setChapter(e.target.value);
                setCopyMessage("");

                // The original consistency report
                // no longer applies to an edited draft.
                setReport(null);
              }}
            />

          ) : (

            /* EMPTY STATE */

            <div className="empty-state">

              <span className="empty-icon">
                ✦
              </span>

              <h3>
                Your next chapter starts here
              </h3>

              <p>
                Enter your instructions and generate
                a draft using your existing story memory.
              </p>

            </div>

          )}

          {/* CONSISTENCY REPORT */}

          {report && !loading && (

            <div className="report">

              <h2>Consistency report</h2>

              <p className="muted">
                Status: {report.status}
              </p>

              {report.status === "reviewed" &&
                report.contradictions.length === 0 && (

                <p>
                  No contradictions were identified
                  by the checker.
                </p>

              )}

              {report.status !== "reviewed" && (

                <p>
                  Validation was not completed.
                  Review the draft manually.
                </p>

              )}

              {report.contradictions.map(
                (issue, index) => (

                  <article
                    className="issue"
                    key={index}
                  >

                    <h3>
                      {issue.category}
                    </h3>

                    <p>
                      {issue.description}
                    </p>

                    <p>
                      <strong>
                        Historical evidence:
                      </strong>{" "}
                      {issue.historical_evidence}
                    </p>

                    <p>
                      <strong>
                        Draft evidence:
                      </strong>{" "}
                      {issue.draft_evidence}
                    </p>

                    <p>
                      <strong>
                        Suggested fix:
                      </strong>{" "}
                      {issue.suggested_fix}
                    </p>

                  </article>

                )
              )}

            </div>

          )}

        </section>

      </main>

      {/* CHARACTER MEMORY DASHBOARD */}

      {!DEMO_MODE && manuscriptId && (

        <MemoryDashboard
          key={manuscriptId}
          manuscriptId={manuscriptId}
        />

      )}

    </div>

  );
}

export default App;
