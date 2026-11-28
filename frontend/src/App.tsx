
import MemoryDashboard from "./compnents/MemoryDashboard";
import "./App.css";
import { useEffect, useState } from "react";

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
};
const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const DEMO_MODE =
  import.meta.env.VITE_DEMO_MODE === "true";

type Manuscript = {
  manuscript_id: string;

  filename: string;
  chapters: number;
  next_chapter: number;
  chunks: number;
  status: string;
};

function App() {

const [manuscripts, setManuscripts] = useState<Manuscript[]>([]);
const [libraryLoading, setLibraryLoading] = useState(false);
const [libraryError, setLibraryError] = useState("");

  const [manuscriptId, setManuscriptId] = useState("sample_story");
  const [chapterNumber, setChapterNumber] = useState(4);
  const [instructions, setInstructions] = useState(
    "Write Chapter 4 where Alex confronts Sarah about the secret letter."
  );
const [generationStatus, setGenerationStatus] = useState("");
  const [chapter, setChapter] = useState("");
  const [report, setReport] = useState<ConsistencyReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");


async function fetchManuscripts() {
  setLibraryLoading(true);
  setLibraryError("");

  try {
    const response = await fetch(`${API_URL}/manuscripts`);

    if (!response.ok) {
      throw new Error("Unable to load manuscripts.");
    }

    const data = await response.json();

    setManuscripts(data.manuscripts ?? []);
  } catch (err) {
    setLibraryError(
      err instanceof Error ? err.message : "Library loading failed."
    );
  } finally {
    setLibraryLoading(false);
  }
}

useEffect(() => {
  void fetchManuscripts();
}, []);

async function uploadManuscript() {
  if (!selectedFile) {
    setUploadMessage("Please select a .txt manuscript.");
    return;
  }
  setSelectedFile(null);
  await fetchManuscripts();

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

    // Automatically select the newly uploaded manuscript.
    setManuscriptId(data.manuscript_id);

    // Prepare the next chapter number.
    setChapterNumber(data.chapters + 1);

    setChapter("");
    setReport(null);

    setUploadMessage(
      `Uploaded successfully! ${data.chapters} chapters ` +
      `and ${data.chunks} chunks indexed.`
    );

    setSelectedFile(null);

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



  async function generateChapter() {
    setGenerationStatus("Preparing chapter generation...");
    if (!manuscriptId.trim() || !instructions.trim()) {
      setError("Enter a manuscript ID and chapter instructions.");
      return;
    }

    if (!Number.isInteger(chapterNumber) || chapterNumber < 1) {
      setError("Enter a valid chapter number.");
      return;
    }

    setLoading(true);
    setError("");
    setChapter("");
    setReport(null);

    try {
      const response = await fetch(`${API_URL}/generate-chapter`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          manuscript_id: manuscriptId.trim(),
          chapter_number: chapterNumber,
          chapter_instructions: instructions,
          top_k: 5
        })
      });

      let data: ChapterResponse & {
        detail?: string;
      } = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : `Request failed: ${response.status}`
        );
      }
      if (DEMO_MODE) {
        if (!data.job_id) {
        throw new Error("No generation job ID received.");
      }

      data = await pollGenerationJob(data.job_id);
    }

      // Supports two common backend response keys.
      // We will confirm the actual key against your API.
      const generatedText =
        data.generated_chapter ?? data.chapter;

      if (typeof generatedText !== "string") {
        throw new Error(
          "The API succeeded, but the generated chapter field " +
          "was not found. Check the response key in rag_pipeline.py."
        );
      }

      setChapter(generatedText);
      setReport(data.consistency_report ?? null);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong."
      );
    } finally {
    setGenerationStatus("");
      setLoading(false);
    }
  }

async function pollGenerationJob(
  jobId: string
): Promise<ChapterResponse> {
  const deadline = Date.now() + 15 * 60 * 1000;

  while (Date.now() < deadline) {
    await new Promise(resolve =>
      setTimeout(resolve, 3000)
    );

    const response = await fetch(
      `${API_URL}/jobs/${encodeURIComponent(jobId)}`,
      { cache: "no-store" }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data.detail || "Unable to check generation status."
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
        data.message || "Chapter generation failed."
      );
    }
  }

  throw new Error(
    "Generation is taking longer than expected."
  );
}


  return (
    <div className="app-shell">
      <header className="header">
        {DEMO_MODE && (
  <div className="demo-banner">
    <strong>StoryForge — Public Demo</strong>
    <p>
      Explore AI-powered chapter generation using
      our sample manuscript. Manuscript uploads and
      memory editing are available in the full application.
    </p>
    <p>
      Generation uses a locally hosted AI model
      and may take several minutes.
    </p>
  </div>
)}
        <div>
          <span className="eyebrow">AI WRITING WORKSPACE</span>
          <h1>StoryForge RAG</h1>
          <p>Write new chapters without losing your story's history.</p>
        </div>
        <span className="local-badge">Local AI</span>
      </header>
{!DEMO_MODE && (
<section className="upload-panel">
  <div>
    <h2>Upload manuscript</h2>
    <p className="muted">
      Upload an existing story to build its searchable memory.
      Supports UTF-8 .txt files with numbered chapter headings.
    </p>
  </div>

  <div className="upload-controls">
    <input
      type="file"
      accept=".txt,text/plain"
      aria-label="Select manuscript"
      onChange={(e) => {
        setSelectedFile(e.target.files?.[0] ?? null);
        setUploadMessage("");
      }}
    />

    <button
      onClick={uploadManuscript}
      disabled={uploading || !selectedFile}
    >
      {uploading ? "Processing..." : "Upload manuscript"}
    </button>
  </div>

  {uploadMessage && (
    <p className="upload-message" role="status">
      {uploadMessage}
    </p>
  )}
</section>)}

<section className="library-panel">
  <div className="library-heading">
    <div>
      <h2>My Manuscripts</h2>
      <p className="muted">
        Select a manuscript to continue writing.
      </p>
    </div>

    <button
      className="secondary-button"
      onClick={fetchManuscripts}
      disabled={libraryLoading}
    >
      {libraryLoading ? "Loading..." : "Refresh"}
    </button>
  </div>

  {libraryError && (
    <p className="error" role="alert">{libraryError}</p>
  )}

  {manuscripts.length === 0 && !libraryLoading && (
    <p className="muted">
      No manuscripts found. Upload your first story above.
    </p>
  )}

  <div className="manuscript-grid">
    {manuscripts.map((manuscript) => (
      <button
        key={manuscript.manuscript_id}
        type="button"
        className={
          "manuscript-card " +
          (manuscriptId === manuscript.manuscript_id
            ? "selected"
            : "")
        }
        onClick={() => {
          setManuscriptId(manuscript.manuscript_id);
          setChapterNumber(manuscript.next_chapter);
          setChapter("");
          setReport(null);
        }}
        disabled={manuscript.status !== "ready"}
      >
        <span className="manuscript-icon">📖</span>

        <strong>{manuscript.filename}</strong>

        <span className="manuscript-details">
          {manuscript.chapters} chapters · {manuscript.chunks} chunks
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
    


      <main className="workspace">
        <section className="panel">
          <h2>Chapter settings</h2>
          <p className="muted">
            Select your manuscript and describe what happens next.
          </p>

          <label htmlFor="manuscript">Manuscript ID</label>
          <input
            id="manuscript"
            value={manuscriptId}
            onChange={(e) => setManuscriptId(e.target.value)}
          />

          <label htmlFor="chapter-number">Chapter number</label>
          <input
            id="chapter-number"
            type="number"
            min="1"
            value={chapterNumber}
            onChange={(e) =>
              setChapterNumber(Number(e.target.value))
            }
          />

          <label htmlFor="instructions">Writing instructions</label>
          <textarea
            id="instructions"
            rows={8}
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
            placeholder="Describe what should happen in this chapter..."
          />

          <button
            onClick={generateChapter}
            disabled={loading}
          >
           {loading && (
  <div className="generation-status">
    <div className="generation-spinner" />

    <p>
      {generationStatus || "Generating chapter..."}
    </p>

    <small>
      Please keep this page open.
      Local AI processing may take several minutes.
    </small>
  </div>
)}
          </button>

          {error && <p className="error" role="alert">{error}</p>}
        </section>

        <section className="panel output-panel">
          <div className="section-heading">
            <h2>Chapter draft</h2>
            {chapter && (
              <button
                className="secondary-button"
                onClick={() =>
                  navigator.clipboard.writeText(chapter)
                }
              >
                Copy
              </button>
            )}
          </div>

          {chapter ? (
            <textarea
              className="chapter-editor"
              aria-label="Generated chapter draft"
              value={chapter}
              onChange={(e) => setChapter(e.target.value)}
            />
          ) : (
            <div className="empty-state">
              <span className="empty-icon">✦</span>
              <h3>Your next chapter starts here</h3>
              <p>
                Enter your instructions and generate a draft
                using your existing story memory.
              </p>
            </div>
          )}

          {report && (
            <div className="report">
              <h2>Consistency report</h2>
              <p className="muted">Status: {report.status}</p>

              {report.status === "reviewed" &&
                report.contradictions.length === 0 && (
                  <p>No contradictions were identified by the checker.</p>
                )}

              {report.status !== "reviewed" && (
                <p>
                  Validation was not completed. Review the draft manually.
                </p>
              )}

              {report.contradictions.map((issue, index) => (
                <article className="issue" key={index}>
                  <h3>{issue.category}</h3>
                  <p>{issue.description}</p>
                  <p><strong>Historical evidence:</strong> {issue.historical_evidence}</p>
                  <p><strong>Draft evidence:</strong> {issue.draft_evidence}</p>
                  <p><strong>Suggested fix:</strong> {issue.suggested_fix}</p>
                </article>
              ))}
            </div>
          )}
        </section>
      </main>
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
