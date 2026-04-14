"""
Short code generation with collision retry.

Traceability:
  - REQ-SHORT-002: Generate collision-resistant unique short codes matching ^[a-zA-Z0-9]{6,10}$.
  - REQ-SHORT-005: Supports safe duplicate handling by avoiding code conflicts.
"""

import re
import secrets
import string

from sqlalchemy.orm import Session

from src.models.url import ShortenedURL

# REQ-SHORT-002: Alphanumeric character set (a-z, A-Z, 0-9).
ALPHABET = string.ascii_letters + string.digits

# REQ-SHORT-002: Codes MUST match this pattern.
CODE_PATTERN = re.compile(r"^[a-zA-Z0-9]{6,10}$")

MAX_RETRIES = 5


def generate_short_code(length: int = 7) -> str:
    """Generate a random alphanumeric short code.

    REQ-SHORT-002: The code MUST be a random alphanumeric string
    between 6 and 10 characters.

    Args:
        length: Number of characters (must be 6–10 inclusive).

    Returns:
        A random alphanumeric string of the given length.
    """
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def generate_unique_code(db: Session, length: int = 7, max_retries: int = MAX_RETRIES) -> str:
    """Generate a short code that does not yet exist in the database.

    REQ-SHORT-002: Each generated short code MUST be unique; no two URLs
    SHALL share the same code. The system MUST retry generation if a
    collision is detected, up to max_retries attempts.

    Args:
        db: Active database session for collision checks.
        length: Number of characters for the short code.
        max_retries: Maximum generation attempts before raising an error.

    Returns:
        A unique short code not present in the shortened_urls table.

    Raises:
        RuntimeError: If a unique code cannot be generated within max_retries attempts.
    """
    for _ in range(max_retries):
        code = generate_short_code(length)

        # REQ-SHORT-002: Check for collision against existing short codes.
        exists = db.query(ShortenedURL.id).filter(
            ShortenedURL.short_code == code
        ).first()

        if exists is None:
            return code

    # REQ-SHORT-002: MUST return HTTP 500 after exhausting retries.
    raise RuntimeError(
        f"Failed to generate a unique short code after {max_retries} attempts"
    )
