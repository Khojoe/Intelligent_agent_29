"""Run the ten test questions and the follow-up test; write evidence/results.md.

Run from inside lab05/ after python ingest.py:
  python run_questions.py
The Correct? and Grounded? columns are for you: open each answer and judge it yourself.
"""
import re
import time
from pathlib import Path

from rag_agent import REFUSAL, answer

HERE = Path(__file__).parent
PAUSE_SECONDS = 5


def load_questions() -> list:
    rows = []
    for line in (HERE / "tests" / "questions.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].isdigit():
            expected = [s.strip() for s in cells[4].split(",")]
            rows.append({"n": int(cells[0]), "type": cells[1], "question": cells[2],
                         "expected": cells[3], "sources": [s for s in expected if s.endswith(".md")]})
    return rows


def auto_check(row: dict, answer_text: str) -> str:
    cited = set(re.findall(r"\[([\w.\-]+\.md)\]", answer_text))
    refused = REFUSAL.lower() in answer_text.lower()
    if not row["sources"]:
        return "refused (as expected)" if refused else "DID NOT REFUSE"
    if refused:
        return "refused (should have answered)"
    missing = [s for s in row["sources"] if s not in cited]
    return "cites expected source(s)" if not missing else "missing citation: " + ", ".join(missing)


def run_all(collection=None, pause: float = PAUSE_SECONDS) -> list:
    results = []
    for row in load_questions():
        out = answer(row["question"], [], collection=collection)
        row = dict(row, answer=out["answer"], retrieved=[c["source"] for c in out["chunks"]])
        row["auto"] = auto_check(row, out["answer"])
        results.append(row)
        print(f"Q{row['n']}: {row['auto']}")
        time.sleep(pause)
    return results


def follow_up(collection=None) -> dict:
    history: list = []
    answer("What time does the laboratory open on Saturday?", history, collection=collection)
    out = answer("What about Sunday?", history, collection=collection)
    return {"standalone": out["standalone"], "answer": out["answer"],
            "retrieved": [c["source"] for c in out["chunks"]]}


def write_results(results: list, fu: dict, path: Path):
    lines = ["# Results: ten test questions\n",
             "Auto-check only tests citations and refusals. **Fill in Correct? and Grounded? yourself** "
             "after reading each answer (grounded = every claim comes from the retrieved text).\n",
             "| # | Question | Answer | Sources cited / retrieved | Auto-check | Correct? | Grounded? |",
             "|---|----------|--------|---------------------------|-----------|----------|-----------|"]
    for r in results:
        cited = ", ".join(sorted(set(re.findall(r"\[([\w.\-]+\.md)\]", r["answer"])))) or "none"
        answer_text = r["answer"].replace("\n", " ").replace("|", "/")
        lines.append(f"| {r['n']} | {r['question']} | {answer_text} | cited: {cited}; retrieved: "
                     f"{', '.join(r['retrieved'])} | {r['auto']} | [your call] | [your call] |")
    lines += ["", "## Follow-up test", "",
              "Asked: 'What time does the laboratory open on Saturday?' then 'What about Sunday?'",
              f"- Rewritten as: {fu['standalone']}",
              f"- Retrieved from: {', '.join(fu['retrieved'])}",
              f"- Answer: {fu['answer'].replace(chr(10), ' ')}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    (HERE / "evidence").mkdir(exist_ok=True)
    res = run_all()
    write_results(res, follow_up(), HERE / "evidence" / "results.md")
    print("\nWrote evidence/results.md")