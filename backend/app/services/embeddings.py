"""Dual-mode text embedding service (`local` deterministic + `gemini`/`vertex` cloud).

Every vector returned by this module is guaranteed to have:
1. Exact length `EMBEDDING_DIM` (768), matching `Vector(768)` in `document_chunks`.
2. Unit L2 length (`1.0`), ensuring accurate cosine similarity in `pgvector` even when
   `gemini-embedding-001` truncates 3,072 dimensions down to 768.
"""

import hashlib
import math
import re
from functools import lru_cache

from google import genai
from google.genai import types

from app.core.config import get_settings

# Must match `mapped_column(Vector(768))` on `DocumentChunks.embedding`.
EMBEDDING_DIM = 768

# Cloud APIs cap how many texts can be embedded in a single HTTP request (often 100).
# Batching 64 chunks per request stays safely under cloud limits while staying fast.
_CLOUD_BATCH_SIZE = 64

# Matches lowercase alphanumeric words AND keeps hyphenated technical identifiers
# (such as "err-402" or "sku-nd-x400-w") together as a single token.
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# `frozenset` is an immutable hash set with O(1) lookup speed. Skipping common filler
# words stops two unrelated sentences from scoring similar just for sharing "the"/"is".
_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "do",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)


def _l2_normalize(vector: list[float]) -> list[float]:
    """Scales a vector so its geometric Euclidean (L2) length equals `1.0`.

    Why we need this for BOTH cloud and local modes:
    - `gemini-embedding-001` natively outputs unit-length 3,072-dim vectors. When we
      request `output_dimensionality=768`, the API slices the first 768 numbers, whose
      length is < 1.0 unless we re-normalize them.
    - Once two vectors have unit length 1.0, cosine similarity depends purely on the
      angle (meaning) between them, never on how long the original paragraph was.
    """
    if not vector:
        return []

    # L2 norm formula (Pythagorean theorem in 768 dimensions): sqrt(x0^2 + x1^2 + ...)
    norm = math.sqrt(sum(val * val for val in vector))

    # Safety guard against an all-zeros vector:
    # - In Python, `val / 0.0` would crash with `ZeroDivisionError`.
    # - In PostgreSQL `pgvector`, cosine distance on `[0, 0, ...]` divides by zero and
    #   yields `NaN`, corrupting ORDER BY rankings. Pointing along axis 0 avoids both!
    if norm == 0.0:
        return [1.0, *([0.0] * (len(vector) - 1))]

    return [val / norm for val in vector]


def _hash_accumulate(vec: list[float], feature: str, weight: float = 1.0) -> None:
    """Projects one string feature into a deterministic bucket (0..767) with a ±1 sign.

    Why `hashlib.blake2b` instead of Python's built-in `hash()`?
    - Python randomizes `hash("hello")` on every new process (`PYTHONHASHSEED`).
      If we used `hash()`, chunks ingested in one command would never match queries run
      later in FastAPI! `blake2b` produces identical bytes across every OS and restart.

    Why a `+1.0` / `-1.0` sign ("Signed Feature Hashing")?
    - If two unrelated words happen to land in the same bucket `idx`, random ±1 signs
      make collisions cancel out toward 0 on average instead of inflating similarity!
    """
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM
    sign = 1.0 if (digest[4] & 1) == 0 else -1.0
    vec[idx] += weight * sign


def _embed_local_one(text: str) -> list[float]:
    """Builds a deterministic 768-dim unit vector offline via token + bigram hashing."""
    vec = [0.0] * EMBEDDING_DIM

    raw_tokens = _TOKEN_RE.findall(text.lower())
    tokens = [tok for tok in raw_tokens if tok not in _STOP_WORDS]

    # Fallback if the input only contained punctuation or stop words (e.g., "???"):
    # hash the raw stripped text so even unusual inputs map deterministically.
    if not tokens:
        _hash_accumulate(vec, text.strip() or "__empty__", weight=1.0)
        return _l2_normalize(vec)

    for tok in tokens:
        _hash_accumulate(vec, tok, weight=1.0)

        # Also index sub-parts of hyphenated codes (e.g., "sku-nd-x400-w" -> "x400")
        # at half weight so partial code queries still match the full SKU!
        if "-" in tok:
            for part in tok.split("-"):
                if part and part not in _STOP_WORDS:
                    _hash_accumulate(vec, part, weight=0.5)

    # Add adjacent word pairs ("bigrams") with a slight boost (1.2x) so multi-word
    # phrases like "executive_severance" carry stronger signal than isolated words.
    for i in range(len(tokens) - 1):
        bigram = f"{tokens[i]}_{tokens[i + 1]}"
        _hash_accumulate(vec, bigram, weight=1.2)

    return _l2_normalize(vec)


@lru_cache(maxsize=4)
def _get_genai_client(
    provider: str,
    api_key: str | None,
    project: str | None,
    location: str,
) -> genai.Client:
    """Creates and caches a `google-genai` Client for either Gemini API or Vertex AI.

    Why cache the client with `@lru_cache`?
    - `genai.Client` manages an underlying HTTP connection pool. Reusing one client
      avoids paying slow TCP/TLS handshake overhead on every search query!
    - Passing config values as explicit arguments means if tests ever swap settings,
      `lru_cache` automatically keys each unique configuration safely.
    """
    if provider == "gemini":
        if not api_key:
            raise ValueError(
                "EMBEDDING_PROVIDER='gemini' requires GEMINI_API_KEY to be set in .env"
            )
        return genai.Client(api_key=api_key)

    if provider == "vertex":
        if not project:
            raise ValueError(
                "EMBEDDING_PROVIDER='vertex' requires GCP_PROJECT_ID to be set in .env"
            )
        return genai.Client(vertexai=True, project=project, location=location)

    raise ValueError(f"Unsupported cloud embedding provider: {provider!r}")


def _embed_cloud_texts(texts: list[str], task_type: str) -> list[list[float]]:
    """Embeds `texts` in safe batches of 64 via `google-genai` and L2-normalizes."""
    settings = get_settings()
    client = _get_genai_client(
        provider=settings.embedding_provider,
        api_key=settings.gemini_api_key,
        project=settings.gcp_project_id,
        location=settings.gcp_location,
    )

    all_vectors: list[list[float]] = []

    # Step through `texts` in slices of `_CLOUD_BATCH_SIZE` (64) so ingesting hundreds
    # of chunks never hits per-request API batch limits AND avoids 1-by-1 HTTP latency.
    for start in range(0, len(texts), _CLOUD_BATCH_SIZE):
        batch = texts[start : start + _CLOUD_BATCH_SIZE]
        response = client.models.embed_content(
            model=settings.embedding_model,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=EMBEDDING_DIM,
            ),
        )

        embeddings = response.embeddings or []
        if len(embeddings) != len(batch):
            raise ValueError(
                f"Expected {len(batch)} embeddings from {settings.embedding_model}, "
                f"got {len(embeddings)}."
            )

        for emb in embeddings:
            if not emb.values or len(emb.values) != EMBEDDING_DIM:
                actual = len(emb.values) if emb.values else 0
                raise ValueError(
                    f"Expected {EMBEDDING_DIM}-dim vector, got {actual}-dim vector."
                )
            # Manual L2 normalization is required for `gemini-embedding-001` whenever
            # `output_dimensionality` is smaller than the full 3,072 native dimensions.
            all_vectors.append(_l2_normalize(list(emb.values)))

    return all_vectors


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[list[float]]:
    """Embeds a batch of strings into 768-dim L2-normalized vectors.

    Routes automatically based on `EMBEDDING_PROVIDER` in `.env`:
    - `"local"`: offline, deterministic signed feature hashing (ideal for CI/tests).
    - `"gemini"` / `"vertex"`: Google GenAI neural embeddings (`gemini-embedding-001`).
    """
    # Short-circuit empty inputs so callers never trigger empty API calls.
    if not texts:
        return []

    provider = get_settings().embedding_provider.lower()
    if provider == "local":
        return [_embed_local_one(text) for text in texts]

    if provider in ("gemini", "vertex"):
        return _embed_cloud_texts(texts, task_type=task_type)

    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: {provider!r}")


def embed_query(text: str) -> list[float]:
    """Embeds a single user search query into a 768-dim L2-normalized vector.

    Uses `task_type="RETRIEVAL_QUERY"` ("asymmetric retrieval"): short user questions
    are projected into the exact neighborhood where matching `RETRIEVAL_DOCUMENT`
    passages live. Delegating to `embed_texts` keeps all routing & normalization DRY.
    """
    if not text or not text.strip():
        raise ValueError("Query text must not be empty.")

    return embed_texts([text], task_type="RETRIEVAL_QUERY")[0]
