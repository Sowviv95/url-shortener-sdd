"""
Tests for short code generation utility.

Covers:
  - REQ-SHORT-002: Unique short code generation
  - REQ-SHORT-002: Collision retry logic
"""

import re

import pytest

from src.utils.code_generator import (
    CODE_PATTERN,
    generate_short_code,
    generate_unique_code,
)


class TestGenerateShortCode:
    """REQ-SHORT-002: Generate random alphanumeric short codes."""

    def test_default_length(self):
        code = generate_short_code()
        assert len(code) == 7

    def test_custom_length_6(self):
        code = generate_short_code(length=6)
        assert len(code) == 6

    def test_custom_length_10(self):
        code = generate_short_code(length=10)
        assert len(code) == 10

    def test_matches_pattern(self):
        """REQ-SHORT-002: Code MUST match ^[a-zA-Z0-9]{6,10}$."""
        for length in (6, 7, 8, 9, 10):
            code = generate_short_code(length=length)
            assert re.match(r"^[a-zA-Z0-9]{6,10}$", code)

    def test_codes_are_unique(self):
        """REQ-SHORT-002: Generated codes should be unique (probabilistic)."""
        codes = {generate_short_code() for _ in range(100)}
        assert len(codes) == 100

    def test_code_pattern_constant(self):
        assert CODE_PATTERN.pattern == r"^[a-zA-Z0-9]{6,10}$"


class TestGenerateUniqueCode:
    """REQ-SHORT-002: Unique code generation with collision retry."""

    def test_generates_unique_code(self, db):
        """REQ-SHORT-002: Returns a code not in the database."""
        code = generate_unique_code(db)
        assert re.match(r"^[a-zA-Z0-9]{6,10}$", code)

    def test_retries_exhausted_raises_runtime_error(self, db):
        """REQ-SHORT-002: MUST raise error after max_retries collisions."""
        with pytest.raises(RuntimeError, match="Failed to generate"):
            generate_unique_code(db, max_retries=0)

    def test_code_not_in_database(self, db, seed_url):
        """REQ-SHORT-002: Generated code does not collide with existing."""
        from src.models.url import ShortenedURL
        code = generate_unique_code(db)
        existing = db.query(ShortenedURL).filter_by(short_code=code).first()
        assert existing is None
