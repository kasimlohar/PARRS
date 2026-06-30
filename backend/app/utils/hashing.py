"""File hashing utilities for deduplication."""

from __future__ import annotations

import hashlib


def sha256_hash(data: bytes) -> str:
    """Return the hex SHA-256 digest for the given bytes."""
    return hashlib.sha256(data).hexdigest()
