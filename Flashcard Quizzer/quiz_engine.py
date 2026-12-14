"""Quiz strategies, answer evaluation, and session-only statistics."""

from abc import ABC, abstractmethod
from collections import Counter, deque
from collections.abc import Sequence
from dataclasses import dataclass
from random import Random

from models import Flashcard


class QuizMode(ABC):
    """Select cards and receive exactly one result per selected card."""

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Snapshot the deck and initialize the pending question."""
        self.cards = tuple(cards)
        self._pending: int | None = None

    def next_card(self) -> int | None:
        """Return a deck index, retaining it until its result is recorded."""
        if self._pending is None:
            self._pending = self._select_card()
        return self._pending

    def record_result(self, card_index: int, correct: bool) -> None:
        """Accept a result for the pending card or reject an invalid call."""
        if self._pending is None or card_index != self._pending:
            raise ValueError("Record a result only for the pending card.")
        self._update(card_index, correct)
        self._pending = None

    @abstractmethod
    def _select_card(self) -> int | None:
        """Select the next index, or return None when the mode is finished."""

    def _update(self, card_index: int, correct: bool) -> None:
        """Receive feedback; single-pass modes need no scheduling update."""


class SequentialMode(QuizMode):
    """Present every card once in its original order."""

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Create an ordered queue of deck indices."""
        super().__init__(cards)
        self._remaining = deque(range(len(self.cards)))

    def _select_card(self) -> int | None:
        """Remove the next index from the ordered queue."""
        return self._remaining.popleft() if self._remaining else None


class RandomMode(SequentialMode):
    """Present every card once in shuffled order without changing the deck."""

    def __init__(
        self,
        cards: Sequence[Flashcard],
        rng: Random | None = None,
    ) -> None:
        """Shuffle indices with an optional seeded random generator."""
        super().__init__(cards)
        indices = list(self._remaining)
        generator = rng if rng is not None else Random()
        generator.shuffle(indices)
        self._remaining = deque(indices)


class AdaptiveMode(QuizMode):
    """Alternate priority retries and unseen cards, with bounded attempts.

    Retries come first when both kinds are available. Higher mistake counts
    take priority, with the longest-waiting retry breaking ties. A correct
    answer or three total attempts retires a card for this session.
    """

    MAX_ATTEMPTS = 3

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Initialize unseen cards, retry priorities, and attempt counters."""
        super().__init__(cards)
        self._unseen = deque(range(len(self.cards)))
        self._retries: dict[int, int] = {}
        self._attempts = [0] * len(self.cards)
        self._mistakes = [0] * len(self.cards)
        self._clock = 0
        self._retry_turn = True

    def _select_card(self) -> int | None:
        """Choose a retry or an unseen card without starving either queue."""
        if self._retries and (self._retry_turn or not self._unseen):
            card_index = min(
                self._retries,
                key=lambda index: (
                    -self._mistakes[index],
                    self._retries[index],
                ),
            )
            del self._retries[card_index]
            self._retry_turn = False
            return card_index
        if self._unseen:
            self._retry_turn = True
            return self._unseen.popleft()
        return None

    def _update(self, card_index: int, correct: bool) -> None:
        """Requeue an incorrect card only if it has attempts remaining."""
        self._attempts[card_index] += 1
        self._clock += 1
        if not correct:
            self._mistakes[card_index] += 1
            if self._attempts[card_index] < self.MAX_ATTEMPTS:
                self._retries[card_index] = self._clock


class QuizModeFactory:
    """Construct the strategy selected by a mode name."""

    @staticmethod
    def create(
        mode: str, cards: Sequence[Flashcard], rng: Random | None = None
    ) -> QuizMode:
        """Return a supported strategy, optionally seeding random behavior."""
        name = mode.strip().casefold()
        if name == "sequential":
            return SequentialMode(cards)
        if name == "random":
            return RandomMode(cards, rng)
        if name == "adaptive":
            return AdaptiveMode(cards)
        choices = "Choose sequential, random, or adaptive."
        raise ValueError(f"Unknown quiz mode '{mode}'. {choices}")


@dataclass(frozen=True)
class AnswerResult:
    """Describe an evaluated answer for a terminal-independent caller."""

    card_index: int
    correct: bool
    expected_answer: str


@dataclass(frozen=True)
class CardStats:
    """Snapshot attempts for one card, identified by its deck index."""

    card_index: int
    front: str
    attempts: int
    correct_answers: int

    @property
    def incorrect_answers(self) -> int:
        """Return the number of incorrect attempts for this card."""
        return self.attempts - self.correct_answers


@dataclass(frozen=True)
class SessionStats:
    """Snapshot all card statistics, including cards not yet answered."""

    cards: tuple[CardStats, ...]

    @property
    def total_answered(self) -> int:
        """Count every submitted answer, including retries."""
        return sum(card.attempts for card in self.cards)

    @property
    def correct_answers(self) -> int:
        """Count correct attempts across all cards."""
        return sum(card.correct_answers for card in self.cards)

    @property
    def accuracy(self) -> float:
        """Return attempt-based percentage accuracy, or zero before answers."""
        total = self.total_answered
        return 100.0 * self.correct_answers / total if total else 0.0

    @property
    def missed_terms(self) -> tuple[str, ...]:
        """List ever-missed cards in deck order, numbering duplicate fronts."""
        fronts = Counter(card.front for card in self.cards)
        return tuple(
            (
                f"{card.front} (card {card.card_index + 1})"
                if fronts[card.front] > 1
                else card.front
            )
            for card in self.cards
            if card.incorrect_answers > 0
        )


class QuizSession:
    """Evaluate answers and pass results to the selected strategy."""

    def __init__(self, mode: QuizMode) -> None:
        """Start fresh counters for the strategy's deck snapshot."""
        self.mode = mode
        self.cards = mode.cards
        self._pending: int | None = None
        self._attempts = [0] * len(self.cards)
        self._correct = [0] * len(self.cards)

    def next_card(self) -> int | None:
        """Return the pending card index or ask the strategy for a new one."""
        self._pending = self.mode.next_card()
        return self._pending

    def submit_answer(self, card_index: int, answer: str) -> AnswerResult:
        """Evaluate an answer, update scheduling, and count the attempt.

        Exit commands belong to the caller; all text submitted here is an
        answer. Comparison ignores surrounding whitespace and letter case.
        """
        if self._pending is None or card_index != self._pending:
            raise ValueError("Submit an answer only for the pending card.")
        expected = self.cards[card_index].back
        correct = answer.strip().casefold() == expected.strip().casefold()
        self.mode.record_result(card_index, correct)
        self._attempts[card_index] += 1
        self._correct[card_index] += int(correct)
        self._pending = None
        return AnswerResult(card_index, correct, expected)

    @property
    def stats(self) -> SessionStats:
        """Return an immutable statistics snapshot in original deck order."""
        return SessionStats(
            tuple(
                CardStats(
                    index,
                    card.front,
                    self._attempts[index],
                    self._correct[index],
                )
                for index, card in enumerate(self.cards)
            )
        )
