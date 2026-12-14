"""Verify accepted deck layouts, validation, and actionable file errors."""

import json
from pathlib import Path

import pytest

from models import Flashcard
from utils.file_handler import FlashcardLoadError, load_flashcards


def write_deck(tmp_path: Path, payload: object) -> Path:
    """Serialize test data to an isolated UTF-8 JSON file."""
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_load_valid_flashcards_array(tmp_path: Path) -> None:
    """Load an array in original order without changing valid text."""
    path = write_deck(
        tmp_path,
        [
            {"front": " CPU ", "back": "Central Processing Unit", "extra": 1},
            {"front": "Café", "back": "Coffee"},
        ],
    )
    assert load_flashcards(path) == [
        Flashcard(" CPU ", "Central Processing Unit"),
        Flashcard("Café", "Coffee"),
    ]


def test_load_valid_flashcards_object(tmp_path: Path) -> None:
    """Accept the cards wrapper and ignore additional metadata."""
    path = write_deck(
        tmp_path,
        {"cards": [{"front": "CPU", "back": "processor"}], "title": "Deck"},
    )
    assert load_flashcards(str(path)) == [Flashcard("CPU", "processor")]


def test_load_invalid_json(tmp_path: Path) -> None:
    """Include the source file and syntax location in malformed JSON errors."""
    path = tmp_path / "broken.json"
    path.write_text('{\n  "cards": [\n}', encoding="utf-8")
    with pytest.raises(FlashcardLoadError) as error:
        load_flashcards(path)
    message = str(error.value)
    assert str(path) in message
    assert "Malformed JSON" in message
    assert "line 3" in message and "column 1" in message


@pytest.mark.parametrize("field", ["front", "back"])
def test_load_missing_required_field(tmp_path: Path, field: str) -> None:
    """Identify a missing field and the one-based position of its card."""
    invalid = {"front": "CPU", "back": "processor"}
    del invalid[field]
    valid = {"front": "valid", "back": "valid"}
    path = write_deck(tmp_path, [valid, invalid])
    with pytest.raises(FlashcardLoadError) as error:
        load_flashcards(path)
    assert "card 2" in str(error.value)
    assert f"missing '{field}'" in str(error.value)
    assert str(path) in str(error.value)


def test_load_missing_file(tmp_path: Path) -> None:
    """Translate a missing file into an actionable application exception."""
    path = tmp_path / "missing.json"
    with pytest.raises(FlashcardLoadError, match="Check the path") as error:
        load_flashcards(path)
    assert str(path) in str(error.value)


def test_invalid_path_character() -> None:
    """Reject a NUL-containing path with an actionable application error."""
    with pytest.raises(FlashcardLoadError, match="NUL"):
        load_flashcards("bad\0path.json")


@pytest.mark.parametrize(
    "payload", [None, True, 1, "deck", {}, {"cards": None}, {"cards": {}}]
)
def test_invalid_structure(tmp_path: Path, payload: object) -> None:
    """Reject unsupported top-level data and non-array cards fields."""
    path = write_deck(tmp_path, payload)
    with pytest.raises(FlashcardLoadError, match="array"):
        load_flashcards(path)


@pytest.mark.parametrize("payload", [[], {"cards": []}])
def test_empty_deck(tmp_path: Path, payload: object) -> None:
    """Reject empty decks in either supported layout."""
    path = write_deck(tmp_path, payload)
    with pytest.raises(FlashcardLoadError, match="contains no cards"):
        load_flashcards(path)


@pytest.mark.parametrize("card", [None, True, 1, "card", []])
def test_non_object_card(tmp_path: Path, card: object) -> None:
    """Name the invalid card's position when it is not an object."""
    path = write_deck(tmp_path, [card])
    with pytest.raises(FlashcardLoadError, match="card 1.*expected an object"):
        load_flashcards(path)


@pytest.mark.parametrize("field", ["front", "back"])
@pytest.mark.parametrize("value", [None, True, 1, [], {}, "", " \t\n"])
def test_invalid_field(tmp_path: Path, field: str, value: object) -> None:
    """Require a nonblank string for both card fields."""
    card: dict[str, object] = {"front": "CPU", "back": "processor"}
    card[field] = value
    path = write_deck(tmp_path, [card])
    with pytest.raises(FlashcardLoadError) as error:
        load_flashcards(path)
    message = str(error.value)
    assert "card 1" in message
    assert f"'{field}' must be a nonempty string" in message


def test_directory_path(tmp_path: Path) -> None:
    """Explain that a directory cannot be loaded as a deck."""
    with pytest.raises(FlashcardLoadError, match="Choose a JSON deck file"):
        load_flashcards(tmp_path)


def test_invalid_utf8(tmp_path: Path) -> None:
    """Report the required encoding instead of leaking a decoder error."""
    path = tmp_path / "deck.json"
    path.write_bytes(b"\xff")
    with pytest.raises(FlashcardLoadError, match="UTF-8"):
        load_flashcards(path)


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (PermissionError(13, "Permission denied"), "read permissions"),
        (OSError(5, "Input/output error"), "file is accessible"),
    ],
)
def test_file_read_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: OSError,
    message: str,
) -> None:
    """Simulate OS failures portably without relying on user permissions."""

    def fail_open(self: Path, *, encoding: str) -> None:
        """Raise the selected OS error at the file-access boundary."""
        raise failure

    monkeypatch.setattr(Path, "open", fail_open)
    with pytest.raises(FlashcardLoadError, match=message):
        load_flashcards(tmp_path / "deck.json")
