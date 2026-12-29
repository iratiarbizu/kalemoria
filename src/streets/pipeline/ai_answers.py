"""Questions for the AI and their saved answers.

The project has no API key, so a script cannot ask the AI directly. Each step writes its
questions to data/ai/, the AI answers them once by hand, and the next run reads the answers.
"""

import json
from pathlib import Path

AI_FOLDER = Path(__file__).parent.parent / "data" / "ai"


def read_answers(step):
    """Return the saved answers of a step: {question key: answer}."""
    file = AI_FOLDER / f"{step}_answers.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def write_questions(step, instructions, questions):
    """Save the instructions and the questions: {question key: data}."""
    content = {"instructions": instructions, "questions": questions}
    text = json.dumps(content, ensure_ascii=False, indent=1) + "\n"
    (AI_FOLDER / f"{step}_questions.json").write_text(text, encoding="utf-8")
    pending = [key for key in questions if key not in read_answers(step)]
    print(f"{step}: {len(questions)} questions for the AI, {len(pending)} without an answer")
