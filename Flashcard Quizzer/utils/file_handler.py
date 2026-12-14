"""Load and validate flashcard decks without terminal interaction."""

import json
from pathlib import Path

from models import Flashcard


class FlashcardLoadError(Exception):
    """Indicate a file or data problem that prevents loading a deck."""


def read_json(path: str | Path) -> object:
    """Read UTF-8 JSON, translating expected failures to FlashcardLoadError."""
    source = Path(path)
    if "\0" in str(source):
        raise FlashcardLoadError(
            "Invalid file path: remove the NUL character and try again."
        )
    try:
        with source.open(encoding="utf-8") as deck_file:
            return json.load(deck_file)
    except FileNotFoundError as error:
        raise FlashcardLoadError(
            f"File '{source}' was not found. Check the path to your deck."
        ) from error
    except IsADirectoryError as error:
        raise FlashcardLoadError(
            f"'{source}' is a directory. Choose a JSON deck file."
        ) from error
    except PermissionError as error:
        raise FlashcardLoadError(
            f"Cannot read '{source}'. Check the file's read permissions."
        ) from error
    except UnicodeDecodeError as error:
        raise FlashcardLoadError(
            f"Cannot decode '{source}'. Save the deck as UTF-8 text."
        ) from error
    except json.JSONDecodeError as error:
        raise FlashcardLoadError(
            f"Malformed JSON in '{source}' at line {error.lineno}, "
            f"column {error.colno}: {error.msg}. Fix the JSON syntax."
        ) from error
    except OSError as error:
        raise FlashcardLoadError(
            f"Cannot read '{source}': {error.strerror}. "
            "Check that the file is accessible."
        ) from error


def _validate_card(card: object, position: int, source: Path) -> Flashcard:
    """Validate a card and report its one-based position on failure."""
    location = f"Invalid card {position} in '{source}'"
    if not isinstance(card, dict):
        raise FlashcardLoadError(
            f"{location}: expected an object with 'front' and 'back' fields."
        )

    for field in ("front", "back"):
        if field not in card:
            raise FlashcardLoadError(
                f"{location}: missing '{field}'. Add a nonempty string."
            )
        value = card[field]
        if not isinstance(value, str) or not value.strip():
            raise FlashcardLoadError(
                f"{location}: '{field}' must be a nonempty string."
            )

    return Flashcard(front=card["front"], back=card["back"])


def load_flashcards(path: str | Path) -> list[Flashcard]:
    """Load a nonempty array or a {'cards': [...]} deck of valid flashcards.

    Extra fields are ignored, and original card text is preserved. Reject the
    entire deck on the first invalid card, raising FlashcardLoadError rather
    than returning a partial deck. This function does not print or exit.
    """
    source = Path(path)
    data = read_json(source)
    if isinstance(data, dict):
        if "cards" not in data:
            raise FlashcardLoadError(
                f"Invalid deck in '{source}': missing 'cards'. "
                "Use a JSON array or an object containing a 'cards' array."
            )
        data = data["cards"]

    if not isinstance(data, list):
        raise FlashcardLoadError(
            f"Invalid deck in '{source}': expected a JSON array or an object "
            "containing a 'cards' array."
        )
    if not data:
        raise FlashcardLoadError(
            f"The deck in '{source}' contains no cards. "
            "Add at least one card with 'front' and 'back' strings."
        )

    return [
        _validate_card(card, position, source)
        for position, card in enumerate(data, start=1)
    ]
