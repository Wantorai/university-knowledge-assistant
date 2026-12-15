import re


_PARAGRAPH_BOUNDARY = re.compile(r"\n[ \t]*\n+")
_SENTENCE_BOUNDARY = re.compile(r"[.!?][\"')\]]?(?=\s)")
_WORD_BOUNDARY = re.compile(r"\s+")


def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """Split text into ordered, overlapping character chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be non-negative.")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")
    if not text.strip():
        return []

    chunks: list[str] = []
    start = 0

    while start < len(text):
        limit = min(start + chunk_size, len(text))
        if limit == len(text):
            end = limit
        else:
            end = _last_boundary(_PARAGRAPH_BOUNDARY, text, start, limit, chunk_overlap)
            if end is None:
                end = _last_boundary(_SENTENCE_BOUNDARY, text, start, limit, chunk_overlap)
            if end is None:
                end = _last_boundary(_WORD_BOUNDARY, text, start, limit, chunk_overlap)
            if end is None:
                # A single oversized word has no earlier safe boundary.
                end = limit

        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - chunk_overlap

    return chunks


def _last_boundary(
    pattern: re.Pattern[str], text: str, start: int, limit: int, chunk_overlap: int
) -> int | None:
    """Return the last matching boundary within the current chunk window."""
    boundaries = (match.end() for match in pattern.finditer(text, start, limit))
    return max(
        (boundary for boundary in boundaries if start + chunk_overlap < boundary <= limit),
        default=None,
    )
