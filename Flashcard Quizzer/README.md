# Flashcard Quizzer

A Python command-line study tool that loads JSON flashcards, asks for text
answers, and gives immediate feedback. Choose sequential, random, or adaptive
practice. Every completed or interrupted session shows answered questions,
accuracy, and missed terms; optional per-card statistics give more detail.

## Installation

Use Python 3.10 or newer. The application uses only the Python standard library;
there are no third-party runtime dependencies. Development checks were last
verified with Python 3.13.9.

From the project directory, create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, create it with `python -m venv venv` and activate it in PowerShell
with `venv\Scripts\Activate.ps1`, or in Command Prompt with
`venv\Scripts\activate.bat`.

If the environment already exists, activate it without recreating it.
`requirements.txt` supplies pytest, pytest-cov, Black, flake8, and mypy, along
with additional starter development and optional packages. The application
does not require those additional packages to run.

## Flashcard files

Save decks as UTF-8 JSON. Both layouts are supported.

Array:

```json
[
  {"front": "CPU", "back": "Central Processing Unit"}
]
```

Object containing a `cards` array:

```json
{
  "cards": [
    {"front": "CPU", "back": "Central Processing Unit"}
  ]
}
```

Every card must be an object with lowercase `front` and `back` fields containing
nonempty strings. Whitespace-only values and empty decks are rejected.
Additional fields are ignored, and valid card text and deck order are preserved.
Duplicate fronts are allowed and remain separate cards.

The entire deck is validated before a session starts. Errors identify the file
and, for invalid cards, the one-based card position and problem field. Malformed
JSON errors include a line and column. Missing or unreadable files and invalid
encoding receive helpful messages without raw tracebacks.

The sample decks are `data/glossary.json` (10 cards, array layout) and
`data/python_basics.json` (8 cards, object layout).

## Usage

Run commands from the project directory with the environment activated:

```bash
python main.py --help
python main.py --mode sequential --file data/glossary.json
python main.py -m random -f data/glossary.json
python main.py -m adaptive -f data/python_basics.json
python main.py -f data/python_basics.json --stats
```

| Flag | Behavior |
| --- | --- |
| `-f`, `--file PATH` | Required JSON deck path; relative paths use the current working directory. |
| `-m`, `--mode MODE` | `sequential`, `random`, or `adaptive`; defaults to `sequential`. |
| `--stats` | Adds a per-card table to the mandatory final summary. |
| `-h`, `--help` | Displays help without requiring a deck or starting a session. |

Unknown options, missing required arguments, and unsupported modes produce
argparse usage messages. Mode names on the CLI are lowercase.

### Quiz modes

- **Sequential:** Ask each card once in its original order, even after misses.
- **Random:** Shuffle once and ask each card once without changing the original
  deck. Tests can inject a seeded random generator; the CLI has no seed option.
- **Adaptive:** Begin with unseen cards in deck order. An incorrect answer
  queues that card for retry. When retries and unseen cards both exist, serve
  a retry first, then alternate retries and unseen cards. Choose retries by
  highest mistake count, breaking ties by longest waiting time since requeueing.
  If only one queue has cards, continue from that queue.

In adaptive mode, a card retires after a correct answer or **three total
attempts**, including its first presentation. The session finishes when all
cards retire, so it requires at most three times the deck size in answered
questions. Reaching the limit does not imply that every card was mastered.

For example: answer CPU incorrectly, retry CPU correctly, then move to the next
unseen card. CPU has two attempts and remains listed as a missed term.

### Answers and quitting

Answer comparison removes surrounding whitespace and uses Unicode `casefold()`
for case-insensitive matching. Internal whitespace and punctuation still matter;
there is no fuzzy matching. A blank answer counts as incorrect.

Correct feedback is green; incorrect feedback is red and includes the expected
answer. Color uses ANSI escape sequences and requires a compatible terminal;
the words "Correct" and "Incorrect" also identify the result.

Type `exit` (case-insensitive, ignoring surrounding whitespace), press Ctrl+C,
or end input to quit. On Unix-like terminals, Ctrl+D sends end-of-input;
Windows consoles commonly use Ctrl+Z followed by Enter. Quit commands and
interrupted prompts are not submitted as answers and do not change accuracy.
The word `exit` is reserved, so it cannot be submitted as a flashcard answer.

### Statistics

The final session summary always appears, with or without `--stats`:

| Metric | Definition |
| --- | --- |
| Total answered questions | All submitted answers, including incorrect answers and retries. |
| Accuracy | Correct attempts divided by answered attempts, multiplied by 100; displayed to one decimal place. Zero answers gives `0.0%`. |
| Missed terms | Each card answered incorrectly at least once, in original deck order, even if later corrected. Duplicate fronts are distinguished by one-based card number. `None` means no cards were missed. |

With `--stats`, an additional table lists every card's number, front text,
attempts, correct answers, and incorrect answers, including zero counts for
unanswered cards. Newlines, carriage returns, and tabs inside table values are
shown as `\n`, `\r`, and `\t` so they do not split table rows.

One incorrect answer followed by a correct retry means two answered questions,
one correct answer, and `50.0%` accuracy. All history is session-only; nothing
is saved between runs.

Normal completion and quitting return status 0. Loading/validation errors return
1; invalid CLI arguments return 2. If loading fails or is cancelled before a
session starts, there is no session summary.

## Tests and quality checks

With the environment activated, run:

```bash
python -m pytest tests/
python -m pytest --cov=. --cov-report=term-missing --cov-report=html
python -m black --check .
python -m flake8 .
python -m mypy .
```

Open `htmlcov/index.html` after generating the coverage report. Tests use
temporary files, seeded random generators, and simulated terminal input and
interrupts; no human input is required.

`.coveragerc` measures all application modules and omits only `tests/`, `venv/`,
and `env/`. Its minimum is 81%, enforcing the requirement of more than 80%.
This measures statement coverage, not branch coverage or every possible input.
Black uses a 79-character line length, matching flake8's limit. Mypy runs in
strict mode. Tool configurations exclude virtual environments from project
checks.

Last verified during the 2026-12-12 code review: **86 tests passed**, with
**100% application statement coverage** (250 statements, none missed), and
passing Black, flake8, and mypy checks. Black's root-level check stalled inside
the agent sandbox and passed outside it. These are recorded results, not a
guarantee for other environments or future changes.

## Project structure

```text
main.py                         Small executable entry point
models.py                       Immutable shared Flashcard model
quiz_engine.py                  Strategies, factory, answers, session statistics
ui.py                           Arguments, prompts, feedback, summary tables
utils/file_handler.py           JSON file reading and deck validation
data/                           Two sample decks
tests/test_flashcard_loader.py  Loader and validation tests
tests/test_quiz_modes.py        Strategy and factory tests
tests/test_quiz_engine.py       Answer and statistics tests
tests/test_integration.py       CLI session and regression tests
docs/                           Interaction log and report/pattern references
ai_guidance/                    Prompting and code-review guidance
```

`QuizMode` is an abstract strategy interface. Sequential, random, and adaptive
implementations control selection; the session sends correctness results back
to the selected strategy. `QuizModeFactory.create()` chooses the implementation.
The loader and engine do not perform terminal input/output.

See [the AI interaction log](docs/ai_edit_log.md) for actual milestone prompts,
changes, verification, and student review notes.

See [the final project report](docs/final_report.md) for the project write-up.
