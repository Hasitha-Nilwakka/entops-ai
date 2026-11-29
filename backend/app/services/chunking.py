import math
import re
from dataclasses import dataclass
from functools import lru_cache

import tiktoken

DEFAULT_MAX_TOKENS = 450
DEFAULT_OVERLAP_TOKENS = 60

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
_HR_RE = re.compile(r"^\s*---+\s*$")


@dataclass(slots=True)
class ChunkDraft:
    """Typed chunk payload ready to be embedded and persisted to `document_chunks`."""

    chunk_index: int
    page_number: int | None
    section_title: str
    content: str
    tokens_count: int


@lru_cache(maxsize=1)
def _get_encoding() -> tiktoken.Encoding | None:
    """Loads cl100k_base BPE tokenizer once; returns None if offline without cache."""
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception:
        return None


def count_tokens(text: str) -> int:
    """Counts BPE tokens accurately with a safe ~4 chars/token offline fallback."""
    if not text:
        return 0
    encoding = _get_encoding()
    if encoding is not None:
        return len(encoding.encode(text))
    return max(1, math.ceil(len(text) / 4))


def _split_into_sections(markdown_text: str) -> list[tuple[str, str]]:
    """Groups Markdown lines by ## / ### headings while protecting code fences."""
    in_code_fence = False
    current_h2: str | None = None
    current_h3: str | None = None
    buffer: list[str] = []
    sections: list[tuple[str, str]] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        buffer.clear()
        if not body:
            return
        if current_h2 and current_h3:
            title = f"{current_h2} > {current_h3}"
        else:
            title = current_h2 or current_h3 or "Overview"
        sections.append((title, body))

    for line in markdown_text.splitlines():
        if line.lstrip().startswith("```"):
            in_code_fence = not in_code_fence
            buffer.append(line)
            continue

        if not in_code_fence:
            match = _HEADING_RE.match(line)
            if match:
                hashes, heading_text = match.group(1), match.group(2)
                flush()
                if len(hashes) == 2:
                    current_h2 = heading_text
                    current_h3 = None  # Critical: clear stale child heading!
                elif len(hashes) == 3:
                    current_h3 = heading_text
                # H1 (#) is skipped because `document_title` is prepended to every chunk
                continue

            if _HR_RE.match(line):
                continue

        buffer.append(line)

    flush()  # Critical: emit the final section of the document!
    return sections


def _tail_overlap(paragraphs: list[str], overlap_tokens: int) -> list[str]:
    """Collects up to `overlap_tokens` of trailing context from the completed chunk."""
    if overlap_tokens <= 0 or not paragraphs:
        return []

    collected: list[str] = []
    total_tokens = 0

    for para in reversed(paragraphs):
        para_tokens = count_tokens(para)
        if total_tokens + para_tokens <= overlap_tokens:
            collected.append(para)
            total_tokens += para_tokens
        else:
            break

    if collected:
        return list(reversed(collected))

    # Fallback when even the last single paragraph exceeds `overlap_tokens`:
    # grab only its trailing words up to `overlap_tokens`.
    words = paragraphs[-1].split()
    tail_words = words[-overlap_tokens:]
    while len(tail_words) > 1 and count_tokens(" ".join(tail_words)) > overlap_tokens:
        tail_words = tail_words[1:]
    return [" ".join(tail_words)] if tail_words else []


def _split_single_huge_paragraph(
    para: str,
    max_body_tokens: int,
    overlap_tokens: int,
) -> list[str]:
    """Safety valve for a single paragraph > `max_body_tokens` with no blank lines."""
    words = para.split()
    if not words:
        return []

    pieces: list[str] = []
    start = 0
    while start < len(words):
        end = start + 1
        while (
            end < len(words)
            and count_tokens(" ".join(words[start : end + 1])) <= max_body_tokens
        ):
            end += 1

        pieces.append(" ".join(words[start:end]))
        if end >= len(words):
            break

        # Step forward strictly (> 0) so an infinite loop is mathematically impossible
        window_len = end - start
        overlap_words = min(overlap_tokens, max(0, window_len - 1))
        start = end - overlap_words

    return pieces


def _split_oversized_body(
    body: str,
    max_body_tokens: int,
    overlap_tokens: int,
) -> list[str]:
    """Splits a section body on paragraph breaks (`\\n\\n`) with trailing overlap."""
    if count_tokens(body) <= max_body_tokens:
        return [body]

    raw_paragraphs = [
        p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()
    ]
    paragraphs: list[str] = []
    for para in raw_paragraphs:
        if count_tokens(para) > max_body_tokens:
            paragraphs.extend(
                _split_single_huge_paragraph(para, max_body_tokens, overlap_tokens)
            )
        else:
            paragraphs.append(para)

    chunks: list[str] = []
    current_paras: list[str] = []

    for para in paragraphs:
        candidate = "\n\n".join([*current_paras, para])
        if current_paras and count_tokens(candidate) > max_body_tokens:
            chunks.append("\n\n".join(current_paras))
            overlap_seed = _tail_overlap(current_paras, overlap_tokens)
            # Only prepend overlap if it leaves room for `para` inside the budget
            if (
                overlap_seed
                and count_tokens("\n\n".join([*overlap_seed, para])) <= max_body_tokens
            ):
                current_paras = [*overlap_seed, para]
            else:
                current_paras = [para]
        else:
            current_paras.append(para)

    if current_paras:
        chunks.append("\n\n".join(current_paras))

    return chunks


def chunk_markdown(
    markdown_text: str,
    document_title: str,
    *,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[ChunkDraft]:
    """Splits Markdown into context-prepended, token-counted `ChunkDraft` objects."""
    if not markdown_text or not markdown_text.strip():
        return []

    clean_title = document_title.strip()
    sections = _split_into_sections(markdown_text)
    drafts: list[ChunkDraft] = []
    chunk_index = 0

    for section_title, section_body in sections:
        header = f"Document: {clean_title}\nSection: {section_title}\n\n"
        max_body_tokens = max(64, max_tokens - count_tokens(header))
        safe_overlap = min(overlap_tokens, max_body_tokens // 3)

        for sub_body in _split_oversized_body(
            section_body, max_body_tokens, safe_overlap
        ):
            full_content = f"{header}{sub_body}"
            drafts.append(
                ChunkDraft(
                    chunk_index=chunk_index,
                    page_number=None,
                    section_title=section_title,
                    content=full_content,
                    tokens_count=count_tokens(full_content),
                )
            )
            chunk_index += 1

    return drafts
