"""Tests for text processing utilities."""

import pytest
from utils.text_processing import chunk_text, clean_text, extract_headings, extract_keywords


class TestCleanText:
    def test_remove_excessive_newlines(self):
        text = "Hello\n\n\n\nWorld"
        assert clean_text(text) == "Hello\n\nWorld"

    def test_remove_excessive_spaces(self):
        text = "Hello    World"
        assert clean_text(text) == "Hello World"

    def test_strip_lines(self):
        text = "  Hello  \n  World  "
        assert clean_text(text) == "Hello\n\nWorld"


class TestChunkText:
    def test_single_chunk(self):
        text = "This is a short text."
        chunks = chunk_text(text, chunk_size=1000, overlap=0)
        assert len(chunks) == 1

    def test_multiple_chunks(self):
        text = " ".join(["word"] * 500)
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        assert len(chunks) > 1

    def test_empty_text(self):
        assert chunk_text("") == []

    def test_chunk_structure(self):
        text = "# Heading\n\nThis is a paragraph."
        chunks = chunk_text(text, chunk_size=1000, overlap=0)
        assert len(chunks) == 1
        assert "heading" in chunks[0]
        assert "text" in chunks[0]
        assert "index" in chunks[0]


class TestExtractHeadings:
    def test_extract_headings(self):
        text = "# Title\n\n## Section 1\n\n### Subsection"
        headings = extract_headings(text)
        assert len(headings) >= 2
        assert headings[0]["title"] == "Title"
        assert headings[0]["level"] == 1

    def test_no_headings(self):
        text = "Just a paragraph."
        assert extract_headings(text) == []


class TestExtractKeywords:
    def test_extract_keywords(self):
        text = "Python is a programming language. Python is popular for web development."
        keywords = extract_keywords(text)
        assert "python" in keywords
        assert "programming" in keywords
        assert "popular" in keywords

    def test_empty_text(self):
        assert extract_keywords("") == []
