"""Text processing utilities for chunking, cleaning, and extraction."""

import re
from typing import Optional


def clean_text(text: str) -> str:
    """Clean extracted text by removing excessive whitespace and normalizing."""
    # Remove citation markers like [1], [2], [315]
    text = re.sub(r'\[\d+(?:-\d+)?\]', '', text)
    # Remove cite_note references
    text = re.sub(r'#cite_note-\w+', '', text)
    # Remove table formatting artifacts (pipes and dashes)
    # First remove lines that are just formatting
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # Skip lines that are just pipes, dashes, or whitespace
        if stripped and not re.match(r'^[\|\-\s]+$', stripped):
            # Remove leading/trailing pipes
            stripped = stripped.strip('|').strip()
            # Replace mid-line pipes with colons for readability
            stripped = re.sub(r'\s*\|\s*', ': ', stripped)
            # Clean up double colons
            stripped = re.sub(r':\s*:', ': ', stripped)
            if stripped:
                cleaned_lines.append(stripped)
    text = '\n'.join(cleaned_lines)
    # Replace multiple newlines with double newline
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Replace multiple spaces with single space
    text = re.sub(r' {2,}', ' ', text)
    # Remove empty lines at start and end
    text = text.strip()
    return text


def extract_headings(text: str, max_headings: int = 50) -> list[dict]:
    """Extract headings and their levels from markdown text."""
    headings = []
    pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
    for match in pattern.finditer(text):
        level = len(match.group(1))
        title = match.group(2).strip()
        headings.append({
            "level": level,
            "title": title,
        })
        if len(headings) >= max_headings:
            break
    return headings


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[dict]:
    """Split text into overlapping chunks, trying to respect paragraph and sentence boundaries.

    Splits by any newline boundaries first, then by sentence boundaries if a segment
    still exceeds the chunk size. This handles content from various scrapers (e.g.
    Trafilatura outputs markdown with single newlines between paragraphs).
    """
    if not text.strip():
        return []

    # First clean the text
    text = clean_text(text)

    chunks = []
    # Split by any newline boundary (handles both single \n and double \n\n+)
    paragraphs = re.split(r'\n+', text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    current_chunk = ""
    current_heading = ""
    chunk_index = 0

    def _save_chunk():
        """Save the current chunk and reset with optional overlap."""
        nonlocal current_chunk, current_heading, chunk_index
        chunks.append({
            "text": current_chunk.strip(),
            "heading": current_heading,
            "index": chunk_index,
        })
        chunk_index += 1

        if overlap > 0 and current_chunk:
            words = current_chunk.split()
            overlap_text = " ".join(words[-min(len(words), overlap):])
            current_chunk = overlap_text + "\n\n"
        else:
            current_chunk = ""

    def _split_oversized_para(para: str):
        """Split a paragraph that exceeds chunk_size by sentence boundaries."""
        nonlocal current_chunk, current_heading, chunk_index
        # Split by sentence-ending punctuation followed by space or newline
        sentences = re.split(r'(?<=[.!?])\s+', para)
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            # If a single sentence is still too long, split by clause (comma/semicolon)
            if len(sentence) > chunk_size:
                clauses = re.split(r'(?<=[,;])\s+', sentence)
                for clause in clauses:
                    clause = clause.strip()
                    if not clause:
                        continue
                    if len(current_chunk) + len(clause) + 2 > chunk_size and current_chunk:
                        _save_chunk()
                    current_chunk += clause + " "
            else:
                if len(current_chunk) + len(sentence) + 2 > chunk_size and current_chunk:
                    _save_chunk()
                current_chunk += sentence + " "
        current_chunk = current_chunk.rstrip() + "\n\n"

    for para in paragraphs:
        # Try to detect if this paragraph is a heading
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', para)

        # If this is a heading, update current heading
        if heading_match:
            current_heading = heading_match.group(2).strip()
            # If the current chunk is non-empty, save it and start fresh under the new heading
            if current_chunk.strip():
                _save_chunk()
            current_chunk += para + "\n\n"
            continue

        # If adding this paragraph exceeds chunk size, save current chunk
        if current_chunk and len(current_chunk) + len(para) + 2 > chunk_size:
            _save_chunk()

        # If the paragraph itself is larger than chunk_size, split it further
        if len(para) > chunk_size:
            _split_oversized_para(para)
        else:
            current_chunk += para + "\n\n"

    # Add the last chunk
    if current_chunk.strip():
        chunks.append({
            "text": current_chunk.strip(),
            "heading": current_heading,
            "index": chunk_index,
        })

    return chunks


def extract_keywords(text: str, top_n: int = 20) -> list[str]:
    """Extract important keywords from text using simple frequency-based approach."""
    # Clean text
    text = text.lower()
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
    
    # Common English stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'up', 'about', 'into', 'over', 'after',
        'is', 'are', 'was', 'were', 'been', 'being', 'have', 'has', 'had',
        'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might',
        'shall', 'can', 'need', 'dare', 'ought', 'used', 'this', 'that', 'these',
        'those', 'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves',
        'you', 'your', 'yours', 'yourself', 'he', 'him', 'his', 'himself',
        'she', 'her', 'hers', 'herself', 'it', 'its', 'itself', 'they', 'them',
        'their', 'theirs', 'themselves', 'what', 'which', 'who', 'whom', 'whose',
        'when', 'where', 'why', 'how', 'all', 'each', 'every', 'both', 'few',
        'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
        'own', 'same', 'so', 'than', 'too', 'very', 'just', 'because', 'as',
        'until', 'while', 'if', 'else', 'then', 'also', 'now', 'here', 'there',
        'get', 'got', 'one', 'two', 'like', 'make', 'made', 'use', 'used', 'using',
    }

    words = text.split()
    word_freq = {}
    for word in words:
        if len(word) <= 2 or word in stop_words:
            continue
        word_freq[word] = word_freq.get(word, 0) + 1

    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return [word for word, freq in sorted_words[:top_n]]
