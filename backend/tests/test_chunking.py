import pytest

from app.services.chunking import chunk_text


@pytest.mark.parametrize("text", ["", " \t\n  "])
def test_empty_or_whitespace_text_returns_no_chunks(text: str) -> None:
    assert chunk_text(text) == []


def test_text_shorter_than_chunk_size_is_returned_unchanged() -> None:
    text = "A short paragraph."

    assert chunk_text(text, chunk_size=100) == [text]


def test_long_text_produces_multiple_chunks() -> None:
    chunks = chunk_text("word " * 30, chunk_size=30, chunk_overlap=5)

    assert len(chunks) > 1
    assert all(chunks)
    assert all(len(chunk) <= 30 for chunk in chunks)


def test_consecutive_chunks_preserve_configured_overlap() -> None:
    chunks = chunk_text("abcdefghij klmnopqrst uvwxyz", chunk_size=12, chunk_overlap=3)

    assert len(chunks) > 1
    for previous, current in zip(chunks, chunks[1:]):
        assert previous[-3:] == current[:3]


def test_chunk_order_and_content_are_preserved() -> None:
    text = "Alpha sentence.\n\nBeta sentence.\n\nGamma sentence."
    chunks = chunk_text(text, chunk_size=20, chunk_overlap=5)

    assert chunks[0].startswith("Alpha")
    assert chunks[-1].endswith("sentence.")
    assert _remove_overlaps(chunks, 5) == text


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_chunk_size_must_be_positive(chunk_size: int) -> None:
    with pytest.raises(ValueError, match="chunk_size must be greater than zero"):
        chunk_text("text", chunk_size=chunk_size)


@pytest.mark.parametrize("chunk_overlap", [-1, 10])
def test_chunk_overlap_must_be_in_valid_range(chunk_overlap: int) -> None:
    with pytest.raises(ValueError, match="chunk_overlap"):
        chunk_text("text", chunk_size=10, chunk_overlap=chunk_overlap)


def test_oversized_word_is_split_without_losing_characters() -> None:
    text = "x" * 25
    chunks = chunk_text(text, chunk_size=10, chunk_overlap=2)

    assert _remove_overlaps(chunks, 2) == text


def _remove_overlaps(chunks: list[str], overlap: int) -> str:
    return chunks[0] + "".join(chunk[overlap:] for chunk in chunks[1:])
