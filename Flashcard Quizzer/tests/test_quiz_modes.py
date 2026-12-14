"""Verify strategy selection, ordering, and bounded adaptive scheduling."""

from inspect import isabstract
from random import Random

import pytest

from models import Flashcard
from quiz_engine import (
    AdaptiveMode,
    QuizMode,
    QuizModeFactory,
    RandomMode,
    SequentialMode,
)


def make_cards() -> list[Flashcard]:
    """Build a small deck with independently identifiable cards."""
    return [Flashcard(str(index), str(index)) for index in range(5)]


def finish_mode(mode: QuizMode, correct: bool) -> list[int]:
    """Collect selected indices while answering every card the same way."""
    indices = []
    while (index := mode.next_card()) is not None:
        indices.append(index)
        assert len(indices) <= 3 * len(mode.cards)
        mode.record_result(index, correct)
    return indices


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("sequential", SequentialMode),
        ("random", RandomMode),
        ("adaptive", AdaptiveMode),
    ],
)
def test_quiz_mode_factory(name: str, expected: type[QuizMode]) -> None:
    """Return the requested strategy, including normalized mode names."""
    mode = QuizModeFactory.create(f" {name.upper()} ", make_cards(), Random(5))
    assert type(mode) is expected


def test_unknown_mode() -> None:
    """Reject an unsupported strategy with a helpful message."""
    with pytest.raises(ValueError, match="Choose sequential, random"):
        QuizModeFactory.create("unknown", make_cards())


def test_quiz_mode_is_abstract() -> None:
    """Require a selection algorithm from concrete strategies."""
    assert isabstract(QuizMode)


def test_sequential_order() -> None:
    """Incorrect answers do not cause repeats in sequential mode."""
    assert finish_mode(SequentialMode(make_cards()), False) == list(range(5))


def test_random_order_is_reproducible_and_preserves_deck() -> None:
    """Shuffle indices once without changing or retaining a mutable deck."""
    cards = make_cards()
    original = cards.copy()
    first = RandomMode(cards, Random(17))
    second = RandomMode(cards, Random(17))
    expected = list(range(5))
    Random(17).shuffle(expected)
    assert finish_mode(first, False) == expected
    assert finish_mode(second, True) == expected
    assert cards == original
    cards.clear()
    assert first.cards == tuple(original)


def test_random_visits_every_card() -> None:
    """Seeded random mode visits every card exactly once."""
    indices = finish_mode(RandomMode(make_cards(), Random(29)), True)
    assert sorted(indices) == list(range(5))


def test_adaptive_mode_behavior() -> None:
    """Prioritize a missed card, then alternate unseen cards and retries."""
    mode = AdaptiveMode(make_cards()[:3])
    for expected in [0, 0, 1, 0, 2, 1, 1, 2, 2]:
        assert mode.next_card() == expected
        mode.record_result(expected, False)
    assert mode.next_card() is None


def test_adaptive_correct_retry_retires_card() -> None:
    """A correct retry retires its card without requiring three attempts."""
    mode = AdaptiveMode(make_cards()[:2])
    assert mode.next_card() == 0
    mode.record_result(0, False)
    assert mode.next_card() == 0
    mode.record_result(0, True)
    assert finish_mode(mode, True) == [1]


def test_adaptive_all_correct() -> None:
    """A fully correct deck is presented once in original order."""
    assert finish_mode(AdaptiveMode(make_cards()), True) == list(range(5))


def test_adaptive_single_card_attempt_limit() -> None:
    """A persistently incorrect single card stops after three answers."""
    assert finish_mode(AdaptiveMode(make_cards()[:1]), False) == [0, 0, 0]


def test_pending_card_requires_matching_result() -> None:
    """Repeated selection retains the question and rejects invalid results."""
    mode = SequentialMode(make_cards())
    with pytest.raises(ValueError, match="pending card"):
        mode.record_result(0, True)
    assert mode.next_card() == mode.next_card() == 0
    with pytest.raises(ValueError, match="pending card"):
        mode.record_result(1, True)
    mode.record_result(0, True)
    with pytest.raises(ValueError, match="pending card"):
        mode.record_result(0, True)
    assert mode.next_card() == 1


@pytest.mark.parametrize("name", ["sequential", "random", "adaptive"])
def test_empty_strategy_finishes(name: str) -> None:
    """Allow strategies to finish safely; the loader rejects empty decks."""
    assert QuizModeFactory.create(name, []).next_card() is None
