
import { useEffect, useState } from "react";
import "./MemoryDashboard.css";

type Character = {
  name: string;
  backstory: string;
  personality: string;
  goals: string;
  current_state: string;
  approved: boolean;
};

type Relationship = {
  character_a: string;
  character_b: string;
  relationship_type: string;
  description: string;
  approved: boolean;
};

type StoryEvent = {
  event_description: string;
  characters_involved: string[];
  approved: boolean;
};

type ChapterMemory = {
  chapter_number: number;
  characters: Character[];
  relationships: Relationship[];
  events: StoryEvent[];
};

type MemoryReview = {
  manuscript_id: string;
  chapters: ChapterMemory[];
};

type Category = "characters" | "relationships" | "events";

type Props = {
  manuscriptId: string;
};

const API_URL =
  import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export default function MemoryDashboard({
  manuscriptId
}: Props) {
  const [review, setReview] = useState<MemoryReview | null>(null);
  const [selectedChapter, setSelectedChapter] = useState(0);
  const [category, setCategory] = useState<Category>("characters");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [dirty, setDirty] = useState(false);

  const endpoint =
    `${API_URL}/manuscripts/${encodeURIComponent(manuscriptId)}`;

  useEffect(() => {
    const controller = new AbortController();

    async function loadReview() {
      setLoading(true);
      setError("");
      setReview(null);
      setSelectedChapter(0);

      try {
        const response = await fetch(
          `${endpoint}/memory-review`,
          { signal: controller.signal }
        );

        if (response.status === 404) {
          return;
        }

        if (!response.ok) {
          throw new Error("Unable to load memory review.");
        }

        const data = await response.json();
        setReview(data);

      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load memory."
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadReview();

    return () => controller.abort();
  }, [endpoint]);

  async function extractMemory() {
    setExtracting(true);
    setError("");
    setMessage("");

    try {
      const response = await fetch(
        `${endpoint}/extract-memory`,
        { method: "POST" }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Memory extraction failed."
        );
      }

      setReview(data.review);
      setSelectedChapter(0);
      setDirty(false);

      setMessage(
        data.status === "review_exists"
          ? "Existing memory review loaded."
          : "Memory extraction completed."
      );

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Memory extraction failed."
      );
    } finally {
      setExtracting(false);
    }
  }

async function saveMemory() {
  if (!review || saving) return;

  if (approvedCount === 0) {
    setError("Approve at least one record before saving.");
    return;
  }

  setSaving(true);
  setError("");
  setMessage("");

  try {
    const response = await fetch(
      `${endpoint}/commit-memory`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(review)
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Unable to save memory."
      );
    }

    setDirty(false);

    setMessage(
      `Successfully committed ${data.approved_count} ` +
      `approved records to story memory.`
    );

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Memory saving failed."
    );
  } finally {
    setSaving(false);
  }
}


  function updateItem(
    itemCategory: Category,
    itemIndex: number,
    field: string,
    value: string | boolean | string[]
  ) {
    setReview(previous => {
      if (!previous) return previous;

      const updated = structuredClone(previous);

      const item =
        updated.chapters[selectedChapter][itemCategory][itemIndex];

      Object.assign(item, {
        [field]: value
      });

      return updated;
    });

    setDirty(true);
  }

  function approveAll(approved: boolean) {
    setReview(previous => {
      if (!previous) return previous;

      const updated = structuredClone(previous);

      for (const chapter of updated.chapters) {
        for (const group of [
          chapter.characters,
          chapter.relationships,
          chapter.events
        ]) {
          for (const item of group) {
            item.approved = approved;
          }
        }
      }

      return updated;
    });

    setDirty(true);
  }

  const chapter = review?.chapters[selectedChapter];

  const characterCount =
    review?.chapters.reduce(
      (total, ch) => total + ch.characters.length, 0
    ) ?? 0;

  const relationshipCount =
    review?.chapters.reduce(
      (total, ch) => total + ch.relationships.length, 0
    ) ?? 0;

  const eventCount =
    review?.chapters.reduce(
      (total, ch) => total + ch.events.length, 0
    ) ?? 0;

  const approvedCount =
    review?.chapters.reduce(
      (total, ch) =>
        total +
        [
          ...ch.characters,
          ...ch.relationships,
          ...ch.events
        ].filter(item => item.approved).length,
      0
    ) ?? 0;

  const totalCount =
    characterCount + relationshipCount + eventCount;

  return (
    <section className="memory-dashboard">
      <div className="memory-heading">
        <div>
          <h2>Story Memory</h2>
          <p className="muted">{manuscriptId}</p>
        </div>

        <button
          onClick={extractMemory}
          disabled={extracting || loading || dirty||saving}
        >
          {extracting
            ? "Extracting memory..."
            : "Extract memory"}
        </button>
      </div>

      {loading && (
        <p className="muted">Loading story memory...</p>
      )}

      {extracting && (
        <p className="muted">
          Ollama is analyzing your manuscript.
          This may take several minutes.
        </p>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      {message && <p className="memory-message">{message}</p>}

      {!review && !loading && !extracting && (
        <div className="memory-empty">
          <h3>No memory review available</h3>
          <p className="muted">
            Extract memory to identify characters,
            relationships and important story events.
          </p>
        </div>
      )}

      {review && (
  <fieldset
    disabled={saving || extracting}
    className="memory-fieldset"
  >
    <div className="memory-stats">
            <div className="memory-stat">
              <span>Character records</span>
              <strong>{characterCount}</strong>
            </div>

            <div className="memory-stat">
              <span>Relationship records</span>
              <strong>{relationshipCount}</strong>
            </div>

            <div className="memory-stat">
              <span>Story events</span>
              <strong>{eventCount}</strong>
            </div>
          </div>

          <div className="memory-toolbar">
            <select
              aria-label="Select chapter"
              value={selectedChapter}
              onChange={e =>
                setSelectedChapter(Number(e.target.value))
              }
            >
              {review.chapters.map((ch, index) => (
                <option key={index} value={index}>
                  Chapter {ch.chapter_number}
                </option>
              ))}
            </select>

            <button
              className="secondary-button"
              onClick={() => approveAll(true)}
            >
              Approve all
            </button>

            <button
              className="secondary-button"
              onClick={() => approveAll(false)}
            >
              Reject all
            </button>
          </div>

          <div className="memory-tabs">
            {(["characters", "relationships", "events"] as Category[])
              .map(tab => (
                <button
                  key={tab}
                  className={category === tab ? "active" : ""}
                  onClick={() => setCategory(tab)}
                >
                  {tab}
                </button>
              ))}
          </div>

          {chapter && category === "characters" &&
            chapter.characters.map((character, index) => (
              <article className="memory-card" key={index}>
                <div className="memory-card-heading">
                  <h3>{character.name}</h3>

                  <label className="approval-checkbox">
                    <input
                      type="checkbox"
                      checked={character.approved}
                      onChange={e =>
                        updateItem(
                          "characters",
                          index,
                          "approved",
                          e.target.checked
                        )
                      }
                    />
                    Approve
                  </label>
                </div>

                {([
                  "name",
                  "backstory",
                  "personality",
                  "goals",
                  "current_state"
                ] as const).map(field => (
                  <label className="memory-field" key={field}>
                    {field.replaceAll("_", " ")}

                    <textarea
                      rows={2}
                      value={character[field] ?? ""}
                      onChange={e =>
                        updateItem(
                          "characters",
                          index,
                          field,
                          e.target.value
                        )
                      }
                    />
                  </label>
                ))}
              </article>
            ))}

          {chapter && category === "relationships" &&
            chapter.relationships.map((relationship, index) => (
              <article className="memory-card" key={index}>
                <div className="memory-card-heading">
                  <h3>
                    {relationship.character_a} ↔{" "}
                    {relationship.character_b}
                  </h3>

                  <label className="approval-checkbox">
                    <input
                      type="checkbox"
                      checked={relationship.approved}
                      onChange={e =>
                        updateItem(
                          "relationships",
                          index,
                          "approved",
                          e.target.checked
                        )
                      }
                    />
                    Approve
                  </label>
                </div>

                {([
                  "character_a",
                  "character_b",
                  "relationship_type",
                  "description"
                ] as const).map(field => (
                  <label className="memory-field" key={field}>
                    {field.replaceAll("_", " ")}

                    <textarea
                      rows={2}
                      value={relationship[field] ?? ""}
                      onChange={e =>
                        updateItem(
                          "relationships",
                          index,
                          field,
                          e.target.value
                        )
                      }
                    />
                  </label>
                ))}
              </article>
            ))}

          {chapter && category === "events" &&
            chapter.events.map((event, index) => (
              <article className="memory-card" key={index}>
                <div className="memory-card-heading">
                  <h3>Event {index + 1}</h3>

                  <label className="approval-checkbox">
                    <input
                      type="checkbox"
                      checked={event.approved}
                      onChange={e =>
                        updateItem(
                          "events",
                          index,
                          "approved",
                          e.target.checked
                        )
                      }
                    />
                    Approve
                  </label>
                </div>

                <label className="memory-field">
                  Event description
                  <textarea
                    rows={3}
                    value={event.event_description}
                    onChange={e =>
                      updateItem(
                        "events",
                        index,
                        "event_description",
                        e.target.value
                      )
                    }
                  />
                </label>

                <label className="memory-field">
                  Characters involved
                  <textarea
                    rows={2}
                    value={event.characters_involved.join(", ")}
                    onChange={e =>
                      updateItem(
                        "events",
                        index,
                        "characters_involved",
                        e.target.value.split(",")
                      )
                    }
                  />
                </label>
              </article>
            ))}

          {chapter && chapter[category].length === 0 && (
            <p className="muted">
              No {category} extracted for this chapter.
            </p>
          )}

          

<div className="memory-footer">
  <p>
    {approvedCount} of {totalCount} records approved
  </p>

  <progress
    value={approvedCount}
    max={totalCount || 1}
  />

  <p className="muted">
    {dirty
      ? "You have unsaved changes."
      : "Review extracted information before approval."}
  </p>

  <button
    className="save-memory-button"
    onClick={saveMemory}
    disabled={
      saving ||
      extracting ||
      loading ||
      approvedCount === 0
    }
  >
    {saving
      ? "Saving memory..."
      : "Save Approved Memory"}
  </button>
</div>


        </fieldset>
      )}
    </section>
  );
}
