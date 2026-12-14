# AI-Assisted Development Project Report

**Student Name:** Greg Hein

**Project Title:** Flashcard Quizzer  

**Date:** 12-13-2026

## Executive Summary

Flashcard Quizzer is a Python command-line application developed as a class project to support question-and-answer practice. It loads JSON flashcard decks and provides sequential, random, and adaptive modes, immediate feedback, and session summaries.

OpenAI Codex was guided through prompts, mostly following the assignment milestones while adding additional instructions. During development, generated code, application behavior, and test results were reviewed.

## Project Overview

### Problem Statement

The assignment required a flashcard quiz application. As a study tool, the application helps users practice recalling information and identify terms that need further review. It also provides a foundation for additional datasets and quiz modes.

### Solution Approach

The application separates data loading, quiz behavior, and terminal interaction. This supports additional datasets and modes. Python's standard library supplies runtime functionality; pytest, coverage tooling, Black, flake8, and mypy support development and verification.

### Final Features

- [x] Load and validate JSON arrays or objects containing a `cards` array.
- [x] Offer sequential, random, and adaptive practice.
- [x] Compare answers case-insensitively, ignoring surrounding whitespace.
- [x] Provide green/red feedback and graceful exit, Ctrl+C, and end-of-input handling.
- [x] Always display session totals, accuracy, and missed terms.
- [x] Show optional per-card statistics with `--stats`; history is session-only.

## AI Collaboration Experience

### AI Tools Used

- [x] OpenAI Codex

### Collaboration Workflow

Requests followed assignment milestones for planning, data loading, quiz behavior, CLI development, testing, review, and documentation. Generated work was evaluated by reading code, running the application, and checking test results.

### Most Valuable AI Interactions

#### Example 1: Planning Before Implementation

**Context:** Establish architecture and behavior before coding.

**AI Prompt:** Exact excerpt: “Propose the module structure, interfaces, implementation milestones, and requirement-to-test checklist.”

**AI Response:** Codex proposed separated modules, typed interfaces, milestones, and explicit adaptive retry and statistics rules.

**Your Changes:** The plan was accepted because separating concerns would support additional datasets and quiz modes.

**Outcome:** The accepted plan guided implementation.

#### Example 2: Adaptive Engine Generation

**Context:** Implement quiz strategies and session statistics.

**AI Prompt:** Exact excerpt: “Make random behavior reproducible in tests. Include type hints and docstrings.”

**AI Response:** Codex implemented strategies, a factory, answer evaluation, bounded retries, and injectable randomness.

**Your Changes:** The implementation was accepted without requesting changes because it followed the agreed plan for quiz strategies and session statistics.

**Outcome:** The implementation provided adaptive practice with bounded retries and reproducible random behavior for testing. Milestone verification reported 26 passing tests and 100% engine statement coverage.

#### Example 3: Checklist-Driven Corrections

**Context:** Review generated code for defects and requirement compliance.

**AI Prompt:** Exact excerpt: “Add regression tests for discovered bugs. Avoid unnecessary abstractions or dependencies.”

**AI Response:** Codex corrected NUL-containing API paths and multiline text that broke summary rows.

**Your Changes:** These corrections were accepted because the findings demonstrated the value of checking edge cases that might otherwise have been missed.

**Outcome:** Three regression cases failed before the fixes and passed afterward.

### Challenges with AI Collaboration

Codex initially logged minor follow-ups. After explicit instructions to log only major milestones, it removed those entries. It also generated tests before the testing milestone. No changes were requested because the later testing prompt was expected to address any possible issues. Future projects would specify logging scope and testing timing upfront.

## Software Engineering Practices

### Code Quality Measures

- [x] Code formatting: Black passed; isort was not verified.
- [x] Linting and type checking: flake8 and strict mypy passed.
- [x] Type hints.
- [x] Docstrings and documentation.
- [x] Validation and narrow exception handling.

### Testing Strategy

Tests cover loading, strategies, answer matching, statistics, and CLI integration. Temporary files, seeded randomness, and simulated input/interrupts make checks repeatable. Recorded verification reported 86 passing tests and 100% application statement coverage. This does not establish branch coverage or correctness for every possible input. Development used a mixed implementation/testing sequence; regression tests preceded the review fixes, but the entire project was not test-driven.

### Design Patterns Used

- **Strategy:** The abstract `QuizMode` interface supports sequential, random, and adaptive selection. Result feedback lets adaptive mode requeue incorrect cards.
- **Factory:** `QuizModeFactory.create()` selects the strategy by mode name.

### Code Structure and Organization

`main.py` delegates to `ui.py`, which handles arguments, prompts, feedback, and tables. `utils/file_handler.py` handles loading and validation. `models.py` defines the immutable flashcard model. `quiz_engine.py` handles scheduling, answer evaluation, and statistics.

## Technical Challenges and Solutions

### Challenge 1: Invalid API Paths

**Problem:** A NUL-containing path raised an uncaught `ValueError` through the Python API; ordinary OS command-line arguments cannot contain NUL characters.

**Solution:** Explicit path validation raises an actionable `FlashcardLoadError` without broadly catching all `ValueError`s.

**AI Involvement:** Codex reproduced the failure, added regression tests, and implemented validation.

**Lessons Learned:** Input validation should account for edge cases beyond normal command-line use, and regression tests help confirm that errors are handled clearly and consistently.

### Challenge 2: Multiline Summary Cells

**Problem:** Valid multiline flashcard fronts split summary-table rows.

**Solution:** Escape newlines, carriage returns, and tabs during table rendering while preserving source text and answer behavior.

**AI Involvement:** Codex reproduced the formatting failure and added a regression test and focused fix.

**Lessons Learned:** Valid input can still cause display problems. Formatting should be handled at the presentation layer so the original data and answer-checking behavior remain intact.

## Code Quality Analysis

### Metrics

- Lines of code: 509 physical lines across six application Python files, including blanks, comments, and docstrings.
- Test coverage: 100% application statement coverage; 250 statements, none missed.
- Functions/classes: 29 functions and methods; 11 classes, counted using Python's abstract syntax tree. Both counts exclude tests.
- Linting score: Not applicable; flake8 reports diagnostics rather than a numeric score. The recorded check passed.

### Self-Assessment

Ratings range from 1–5; 5 is excellent.

- **Code Readability: 4/5** — Clear module responsibilities, descriptive names, type hints, and docstrings make the code easy to follow.
- **Code Maintainability: 4/5** — Separating file loading, quiz behavior, and terminal interaction makes changes easier to isolate. The shared quiz-mode interface supports adding modes, although the factory and CLI choices would also need updating.
- **Test Quality: 4/5** — Repeatable unit and integration tests check core behavior, error handling, and important edge cases. Regression tests verify the review fixes. Separate-process CLI tests and branch-coverage measurement could further strengthen confidence.
- **Documentation: 4/5** — The README provides clear setup instructions, usage examples, behavior definitions, and verification commands. Docstrings and the interaction log support understanding and review.

## Learning Outcomes

### Technical Skills Developed

The project improved understanding of coverage measurement, automated testing, design patterns, and Python type hints. Coverage reports identified exercised statements; regression tests verified defect fixes. Quiz modes illustrated Strategy and Factory, while type hints clarified interfaces.

### AI Collaboration Skills

The project strengthened skills in specifying scope and milestone boundaries, reviewing generated code, and checking results before accepting changes. The edge-case corrections showed that an implementation can benefit from further review even when its main features work.

### Software Engineering Insights

Separating responsibilities made the application easier to understand and helped keep fixes focused. Strategy and Factory provided a consistent way to select quiz behavior, while testing and documentation helped verify and explain the intended behavior.

## Reflection

### What Worked Well

Planning before implementation and organizing prompts around milestones helped keep development focused. Running the application, checking test results, and using a review checklist helped to evaluate Codex’s work and identify edge cases.

### What Could Be Improved

Specify logging scope and testing expectations upfront so milestone boundaries are clearer. Review tests as they are generated rather than assume a later testing prompt will address any gaps.

### Future Enhancements

Priority enhancements are a saved study history and configurable retry limits. The history would show progress across sessions but require storage and card identification when decks change. Adjustable retry limits would personalize practice but require validation and tests. These features are not currently implemented.

## Conclusion

This project showed how AI can support development while still requiring clear instructions, review, and verification. It improved understanding of testing, coverage, design patterns, and type hints. Future projects will retain planning, separation of responsibilities, and ongoing review of generated code and test results.

## Appendices

### Appendix A: AI Interaction Log

See [ai_edit_log.md](ai_edit_log.md) for seven milestone entries.

### Appendix B: Code Statistics

December 12, 2026 verification recorded the test, coverage, and quality-check results above. Black passed outside the sandbox after stalling inside it. Both sample decks loaded: 10 glossary cards and 8 Python-basics cards.

Regenerate evidence from the project root with the virtual environment activated:

```bash
python -m pytest --cov=. --cov-report=term-missing --cov-report=html
python -m black --check .
python -m flake8 .
python -m mypy .
```

Coverage excludes tests and virtual environments. Git ignores the generated `htmlcov/index.html`.

### Appendix C: Additional Resources

- [Project README](../README.md)
- [Code review checklist](../ai_guidance/code_review_checklist.md)
- [Design patterns reference](design_patterns.md)
- [Provided report template](report_template.md)


---

