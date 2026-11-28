
import re


def split_into_chapters(text: str) -> list[dict]:
    pattern = r"(?im)^Chapter\s+(\d+)\s*[:.\-–]?\s*.*$"

    matches = list(re.finditer(pattern, text))

    if not matches:
        raise ValueError(
            "No chapter headings found in the manuscript."
        )

    chapters = []

    for i, match in enumerate(matches):
        chapter_number = int(match.group(1))
        start = match.start()

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        chapter_text = text[start:end].strip()

        chapters.append({
            "chapter_number": chapter_number,
            "text": chapter_text
        })

    return chapters


def chunk_manuscript(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
) -> tuple[list[str], list[int]]:

    chapters = split_into_chapters(text)

    all_chunks = []
    chapter_numbers = []

    for chapter in chapters:
        chunks = chunk_text(
            chapter["text"],
            chunk_size=chunk_size,
            overlap=overlap
        )

        for chunk in chunks:
            all_chunks.append(chunk)
            chapter_numbers.append(
                chapter["chapter_number"]
            )

    return all_chunks, chapter_numbers

def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be between 0 and chunk_size."
        )

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks
