"""Verify answer evaluation and session statistics without terminal I/O."""

import pytest

from models import Flashcard
from quiz_engine import AdaptiveMode, QuizSession, SequentialMode


@pytest.mark.parametrize(
    ("answer", "expected", "correct"),
    [
        ("  DEF\t", "def", True),
        ("STRASSE", "Straße", True),
        ("def", " def ", True),
        ("", "def", False),
        ("a  b", "a b", False),
        ("def!", "def", False),
    ],
)
def test_answer_comparison(answer: str, expected: str, correct: bool) -> None:
    """Ignore outer whitespace and case, retaining other differences."""
    session = QuizSession(SequentialMode([Flashcard("term", expected)]))
    assert session.next_card() == 0
    result = session.submit_answer(0, answer)
    assert result.correct is correct
    assert result.expected_answer == expected
    assert result.card_index == 0
    assert session.stats.total_answered == 1
    assert session.stats.correct_answers == int(correct)


def test_zero_answers() -> None:
    """A pending unanswered question does not affect statistics."""
    session = QuizSession(SequentialMode([Flashcard("term", "answer")]))
    assert session.next_card() == 0
    assert session.stats.total_answered == 0
    assert session.stats.correct_answers == 0
    assert session.stats.accuracy == 0.0
    assert session.stats.missed_terms == ()


def test_retry_statistics_and_snapshot() -> None:
    """Count retries and retain ever-missed terms after a correct answer."""
    session = QuizSession(AdaptiveMode([Flashcard("CPU", "processor")]))
    before = session.stats
    assert session.next_card() == 0
    session.submit_answer(0, "wrong")
    assert session.next_card() == 0
    session.submit_answer(0, " PROCESSOR ")
    assert session.next_card() is None
    stats = session.stats
    assert stats.total_answered == 2
    assert stats.correct_answers == 1
    assert stats.accuracy == 50.0
    assert stats.missed_terms == ("CPU",)
    assert stats.cards[0].attempts == 2
    assert stats.cards[0].incorrect_answers == 1
    assert before.total_answered == 0


def test_duplicate_fronts_and_deck_order() -> None:
    """Keep distinct missed cards, numbering repeated fronts in deck order."""
    cards = [
        Flashcard("same", "a"),
        Flashcard("other", "b"),
        Flashcard("same", "c"),
    ]
    session = QuizSession(SequentialMode(cards))
    for index in range(3):
        assert session.next_card() == index
        session.submit_answer(index, "wrong")
    assert session.stats.missed_terms == (
        "same (card 1)",
        "other",
        "same (card 3)",
    )


def test_invalid_submissions_do_not_count() -> None:
    """Reject answers without a pending question or for another card."""
    session = QuizSession(SequentialMode([Flashcard("term", "answer")]))
    with pytest.raises(ValueError, match="pending card"):
        session.submit_answer(0, "answer")
    assert session.next_card() == session.next_card() == 0
    with pytest.raises(ValueError, match="pending card"):
        session.submit_answer(-1, "answer")
    assert session.stats.total_answered == 0
    session.submit_answer(0, "answer")
    with pytest.raises(ValueError, match="pending card"):
        session.submit_answer(0, "answer")
    assert session.stats.total_answered == 1


def test_session_history_does_not_persist() -> None:
    """Starting another session resets attempts and missed terms."""
    cards = [Flashcard("CPU", "processor")]
    first = QuizSession(AdaptiveMode(cards))
    assert first.next_card() == 0
    first.submit_answer(0, "wrong")
    second = QuizSession(AdaptiveMode(cards))
    assert second.stats.total_answered == 0
    assert second.stats.missed_terms == ()
    assert second.next_card() == 0
