"""Shared data models for the Flashcard Quizzer."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Flashcard:
    """Store the original front and back text of a validated flashcard."""

    front: str
    back: str
