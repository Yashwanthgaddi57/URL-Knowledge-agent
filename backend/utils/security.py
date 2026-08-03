"""Security utilities for sanitization and prompt injection protection."""

import re
from typing import Optional


# Patterns for detecting prompt injection attempts
INJECTION_PATTERNS = [
    r"(?i)(ignore|disregard|forget|override)\s+(all\s+)?(previous|above|prior|earlier)\s+(instructions|commands|directives|prompts)",
    r"(?i)(system|user|assistant)\s*(prompt|message|instruction)s?\s*:",
    r"(?i)(you\s+(are\s+)?(now|will\s+act\s+as|are\s+free)|from\s+now\s+on|new\s+(instruction|rule|command))",
    r"(?i)<\|im_start\||<\|im_end\||<\|system\|>|<\|user\|>|<\|assistant\|>",
    r"(?i)\[system\]|\[user\]|\[assistant\]",
]


def sanitize_html(html: str) -> str:
    """Sanitize HTML content by removing scripts, event handlers, and other dangerous elements."""
    # Remove script tags and their content
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove style tags
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove event handlers
    html = re.sub(r'\son\w+\s*=\s*["\'][^"\']*["\']', '', html, flags=re.IGNORECASE)
    # Remove javascript: links
    html = re.sub(r'href\s*=\s*["\']javascript:[^"\']*["\']', '', html, flags=re.IGNORECASE)
    # Remove iframes
    html = re.sub(r'<iframe[^>]*>.*?</iframe>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove embed and object tags
    html = re.sub(r'<(embed|object|applet)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    return html


def sanitize_text(text: str) -> str:
    """Sanitize text content for safe processing."""
    # Remove null bytes
    text = text.replace('\x00', '')
    # Remove control characters except newlines and tabs
    text = re.sub(r'[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    return text.strip()


def detect_prompt_injection(text: str) -> bool:
    """Detect if text contains prompt injection attempts."""
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text):
            return True
    return False


def sanitize_for_llm(text: str) -> str:
    """Sanitize and strip prompt injection attempts from text that will be sent to LLM."""
    # First sanitize basic text
    text = sanitize_text(text)
    
    # For injection patterns, either remove them or flag them
    # We remove the lines containing injection attempts rather than passing them through
    lines = text.split('\n')
    clean_lines = []
    for line in lines:
        if detect_prompt_injection(line):
            # Replace the line with a placeholder rather than passing it through
            clean_lines.append("[Content blocked for security]")
        else:
            clean_lines.append(line)
    
    return '\n'.join(clean_lines)


def limit_text_length(text: str, max_chars: int = 100000) -> str:
    """Limit text to maximum number of characters."""
    if len(text) > max_chars:
        return text[:max_chars] + "\n\n[...truncated...]"
    return text
