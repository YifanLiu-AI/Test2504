"""One logging rule for every desktop recognizer."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import Config


class ConfidenceThreshold:
    config: Config

    def is_high_confidence(self, confidence: float) -> bool:
        """The text log keeps only values strictly above the configured percentage."""
        return confidence > self.config.get("emotion.high_confidence_threshold", 95)
