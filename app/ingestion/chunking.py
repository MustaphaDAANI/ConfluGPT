"""Section-aware chunking. Sizes are in words (450 words is roughly 600 tokens)."""


def chunk_sections(sections, max_words: int = 450, overlap: int = 80) -> list[str]:
    if not 0 <= overlap < max_words:
        raise ValueError("overlap must be smaller than max_words")

    chunks = []
    for heading, text in sections:
        current: list[str] = []
        count = 0
        fresh = False  # does the current chunk hold text not yet emitted?

        def emit():
            body = "\n".join(current)
            chunks.append(f"{heading}\n{body}" if heading else body)

        for line in text.split("\n"):
            words = line.split()
            # A single huge line is cut into pieces.
            step = max_words - overlap
            for start in range(0, len(words), step):
                piece = words[start:start + step]
                if fresh and count + len(piece) > max_words:
                    emit()
                    tail = " ".join(current).split()[-overlap:] if overlap else []
                    current = [" ".join(tail)] if tail else []
                    count = len(tail)
                    fresh = False
                current.append(" ".join(piece))
                count += len(piece)
                fresh = True
        if fresh:
            emit()
    return chunks