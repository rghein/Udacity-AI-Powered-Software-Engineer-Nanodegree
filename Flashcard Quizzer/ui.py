"""Command-line arguments, terminal interaction, and quiz summaries."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from quiz_engine import (
    AdaptiveMode,
    QuizModeFactory,
    QuizSession,
    SessionStats,
)
from utils.file_handler import FlashcardLoadError, load_flashcards

GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def build_parser() -> argparse.ArgumentParser:
    """Describe required deck selection and optional quiz settings."""
    parser = argparse.ArgumentParser(
        description="Practice a JSON flashcard deck in your terminal.",
        epilog="Type exit, use Ctrl+C, or end input to finish with a summary.",
    )
    parser.add_argument(
        "-f", "--file", type=Path, required=True, help="path to a JSON deck"
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=("sequential", "random", "adaptive"),
        default="sequential",
        help="question order (default: sequential)",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="add per-card statistics to the always-shown session summary",
    )
    return parser


def _table(headers: tuple[str, ...], rows: Sequence[tuple[str, ...]]) -> str:
    """Format a table, escaping line breaks and tabs inside cell values."""
    escapes = str.maketrans({"\n": r"\n", "\r": r"\r", "\t": r"\t"})
    table_rows = [
        tuple(value.translate(escapes) for value in row)
        for row in [headers, *rows]
    ]
    widths = [
        max(len(row[index]) for row in table_rows)
        for index in range(len(headers))
    ]
    border = "+-" + "-+-".join("-" * width for width in widths) + "-+"
    lines = [border]
    for row_number, row in enumerate(table_rows):
        cells = [value.ljust(width) for value, width in zip(row, widths)]
        lines.append("| " + " | ".join(cells) + " |")
        if row_number == 0:
            lines.append(border)
    lines.append(border)
    return "\n".join(lines)


def render_summary(stats: SessionStats, detailed: bool = False) -> str:
    """Render required totals and optionally add per-card attempt counts."""
    rows = [
        ("Total answered questions", str(stats.total_answered)),
        ("Accuracy", f"{stats.accuracy:.1f}%"),
    ]
    rows.extend(
        ("Missed terms" if index == 0 else "", term)
        for index, term in enumerate(stats.missed_terms or ("None",))
    )
    summary = "Session summary\n" + _table(("Metric", "Value"), rows)
    if detailed:
        card_rows = [
            (
                str(card.card_index + 1),
                card.front,
                str(card.attempts),
                str(card.correct_answers),
                str(card.incorrect_answers),
            )
            for card in stats.cards
        ]
        summary += "\n\nPer-card statistics\n" + _table(
            ("Card", "Term", "Attempts", "Correct", "Incorrect"), card_rows
        )
    return summary


def run_session(session: QuizSession, detailed: bool = False) -> None:
    """Prompt for answers and summarize normal completion or graceful quits."""
    print("Type 'exit', press Ctrl+C, or end input to quit.")
    if isinstance(session.mode, AdaptiveMode):
        print(
            "Adaptive mode prioritizes retries and alternates with unseen "
            "cards. Each card stops after a correct answer or "
            f"{AdaptiveMode.MAX_ATTEMPTS} total attempts."
        )
    try:
        while (index := session.next_card()) is not None:
            print(f"\nCard {index + 1}: {session.cards[index].front}")
            answer = input("Your answer: ")
            if answer.strip().casefold() == "exit":
                print("Session ended.")
                break
            result = session.submit_answer(index, answer)
            if result.correct:
                print(f"{GREEN}Correct!{RESET}")
            else:
                print(
                    f"{RED}Incorrect. Expected answer: "
                    f"{result.expected_answer}{RESET}"
                )
        else:
            print("\nSession complete.")
    except (KeyboardInterrupt, EOFError):
        print("\nSession ended.")
    print("\n" + render_summary(session.stats, detailed))


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments and run a quiz, reporting expected loading failures."""
    args = build_parser().parse_args(argv)
    try:
        cards = load_flashcards(args.file)
    except FlashcardLoadError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled before the session started.")
        return 0
    mode = QuizModeFactory.create(args.mode, cards)
    run_session(QuizSession(mode), args.stats)
    return 0
