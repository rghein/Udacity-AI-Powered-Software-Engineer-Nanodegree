"""Exercise command-line sessions, errors, feedback, and graceful quitting."""

import json
import runpy
from pathlib import Path

import pytest

from ui import GREEN, RED, RESET, main


@pytest.fixture
def deck(tmp_path: Path) -> Path:
    """Write a three-card deck for CLI integration tests."""
    path = tmp_path / "deck.json"
    path.write_text(
        json.dumps(
            [
                {"front": "CPU", "back": "processor"},
                {"front": "RAM", "back": "memory"},
                {"front": "API", "back": "interface"},
            ]
        ),
        encoding="utf-8",
    )
    return path


def summary_values(output: str) -> dict[str, str]:
    """Read labeled summary values independently of table column spacing."""
    values = {}
    for line in output.splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) == 4 and cells[1]:
            values[cells[1]] = cells[2]
    return values


def test_full_session(
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show immediate colors and the required summary without --stats."""
    answers = iter([" PROCESSOR ", "wrong", "INTERFACE"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert main(["--file", str(deck), "--mode", "sequential"]) == 0
    output = capsys.readouterr().out
    assert f"{GREEN}Correct!{RESET}" in output
    assert f"{RED}Incorrect. Expected answer: memory{RESET}" in output
    values = summary_values(output)
    assert int(values["Total answered questions"]) == 3
    accuracy = float(values["Accuracy"].rstrip("%"))
    assert accuracy == pytest.approx(66.7, abs=0.05)
    assert values["Missed terms"] == "RAM"
    assert output.count("Correct!") == 2
    assert output.count("Incorrect.") == 1
    assert output.count("Session summary") == 1
    assert "Per-card statistics" not in output


@pytest.mark.parametrize("ending", ["exit", "interrupt", "eof"])
def test_graceful_quit(
    ending: str,
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Quitting on the second prompt preserves the first correct answer."""
    calls = 0

    def answer(prompt: str) -> str:
        """Return one answer, then simulate a user ending the session."""
        nonlocal calls
        calls += 1
        if calls == 1:
            return "processor"
        if ending == "interrupt":
            raise KeyboardInterrupt
        if ending == "eof":
            raise EOFError
        return " ExIt "

    monkeypatch.setattr("builtins.input", answer)
    assert main(["-f", str(deck)]) == 0
    output = capsys.readouterr().out
    assert output.count("Session summary") == 1
    assert "Total answered questions | 1" in output
    assert "100.0%" in output
    assert "Incorrect" not in output


@pytest.mark.parametrize("ending", ["exit", "interrupt", "eof"])
def test_zero_answer_exit(
    ending: str,
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Immediate exit still shows zero answers and safe zero accuracy."""

    def answer(prompt: str) -> str:
        """End the session before any answer is submitted."""
        if ending == "interrupt":
            raise KeyboardInterrupt
        if ending == "eof":
            raise EOFError
        return "exit"

    monkeypatch.setattr("builtins.input", answer)
    assert main(["-f", str(deck), "--stats"]) == 0
    output = capsys.readouterr().out
    assert "Total answered questions | 0" in output
    assert "0.0%" in output
    assert "Per-card statistics" in output


def test_adaptive_retry_with_stats(
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A miss retries before the next unseen card and remains reported."""
    answers = iter(["wrong", "processor", "memory", "interface"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert main(["-f", str(deck), "-m", "adaptive", "--stats"]) == 0
    output = capsys.readouterr().out
    assert output.count("Card 1: CPU") == 2
    assert "3 total attempts" in output
    assert "Total answered questions | 4" in output
    assert "75.0%" in output
    assert "Per-card statistics" in output
    assert "Missed terms" in output


@pytest.mark.parametrize("content", [None, "{", "[]", '[{"front": "CPU"}]'])
def test_loading_errors(
    content: str | None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Report expected loading failures without tracebacks."""
    path = tmp_path / "bad.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert main(["-f", str(path)]) == 1
    output = capsys.readouterr()
    assert "Error:" in output.err
    assert "Traceback" not in output.err
    assert "Session summary" not in output.out


@pytest.mark.parametrize(
    "arguments", [[], ["-f", "deck.json", "-m", "invalid"], ["--unknown"]]
)
def test_invalid_arguments(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Let argparse report usage and a clear error with status two."""
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2
    output = capsys.readouterr().err
    assert "usage:" in output and "error:" in output
    assert "Traceback" not in output


def test_help(capsys: pytest.CaptureFixture[str]) -> None:
    """Help describes every flag and the mandatory summary behavior."""
    with pytest.raises(SystemExit) as error:
        main(["--help"])
    assert error.value.code == 0
    output = capsys.readouterr().out
    for text in ["--file", "--mode", "--stats", "always-shown", "Ctrl+C"]:
        assert text in output


def test_entry_point(
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Connect main.py to the CLI and return its successful exit status."""
    monkeypatch.setattr("sys.argv", ["main.py", "-f", str(deck)])
    monkeypatch.setattr("builtins.input", lambda prompt: "exit")
    with pytest.raises(SystemExit) as error:
        runpy.run_path("main.py", run_name="__main__")
    assert error.value.code == 0
    assert capsys.readouterr().out.count("Session summary") == 1


def test_cancel_loading(
    deck: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Handle Ctrl+C during loading before any session exists."""

    def interrupt(path: Path) -> None:
        """Simulate a keyboard interrupt while reading the deck."""
        raise KeyboardInterrupt

    monkeypatch.setattr("ui.load_flashcards", interrupt)
    assert main(["-f", str(deck)]) == 0
    output = capsys.readouterr().out
    assert "Cancelled before the session started" in output
    assert "Session summary" not in output


def test_summary_with_multiline_term(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Keep valid multiline terms inside summary table rows."""
    path = tmp_path / "multiline.json"
    path.write_text(
        json.dumps([{"front": "line1\nline2\tterm\r", "back": "answer"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr("builtins.input", lambda prompt: "wrong")
    assert main(["-f", str(path), "--stats"]) == 0
    summary = capsys.readouterr().out.split("Session summary\n", 1)[1]
    assert r"line1\nline2\tterm\r" in summary
    assert all(
        line.startswith(("+", "|"))
        for line in summary.splitlines()
        if line and line != "Per-card statistics"
    )


def test_invalid_path_error(capsys: pytest.CaptureFixture[str]) -> None:
    """Present invalid paths without propagating a raw ValueError."""
    assert main(["-f", "bad\0path.json"]) == 1
    output = capsys.readouterr()
    assert "NUL" in output.err
    assert "Traceback" not in output.err
