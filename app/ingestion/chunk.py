"""
Text chunking — simple fixed-size character chunking with overlap.
"""


def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list[str]:
    """Split text into fixed-size chunks with overlap.

    Character-based, not token-based — fine for a 24h build.
    The overlap ensures context isn't lost at chunk boundaries.

    Args:
        text: The full document text.
        size: Maximum characters per chunk.
        overlap: Characters of overlap between consecutive chunks.

    Returns:
        List of text chunks.
    """
    if not text or not text.strip():
        return []

    import re
    # Split on sentence boundaries (. ! ?) followed by whitespace, OR on newlines
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text.strip()) if s.strip()]
    if not sentences:
        return []

    chunks = []
    i = 0
    while i < len(sentences):
        chunk_sentences = []
        chunk_len = 0
        
        while i < len(sentences):
            sentence = sentences[i]
            sentence_len = len(sentence)
            
            if not chunk_sentences:
                chunk_sentences.append(sentence)
                chunk_len += sentence_len
                i += 1
            else:
                if chunk_len + 1 + sentence_len > size:
                    break
                chunk_sentences.append(sentence)
                chunk_len += 1 + sentence_len
                i += 1
                
        chunks.append(" ".join(chunk_sentences))
        
        if i >= len(sentences):
            break
            
        overlap_len = 0
        backtrack_count = 0
        for s in reversed(chunk_sentences):
            if backtrack_count == len(chunk_sentences) - 1:
                break
            if overlap_len >= overlap:
                break
            overlap_len += len(s) + (1 if overlap_len > 0 else 0)
            backtrack_count += 1
            
        i -= backtrack_count

    return chunks
