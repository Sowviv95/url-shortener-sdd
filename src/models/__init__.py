"""
Models package.
Imports all models so Base.metadata registers them for table creation.
"""

from src.models.url import ShortenedURL  # noqa: F401
from src.models.referrer import ReferrerStat  # noqa: F401
