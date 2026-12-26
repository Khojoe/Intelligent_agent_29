"""Run the eight test complaints with and without the skill and write evidence/before_after.md.

  python run_tests.py            # all eight, baseline then skill
  python run_tests.py 3 5        # only cases 3 and 5
The table has automatic checks only. Read each reply in evidence/replies/ and
decide the OK? columns yourself (see the note at the top of the output file).
"""
import re, sys, time
from pathlib import Path
import workflow as wf

HERE = Path(__file__).parent
PAUSE_SECONDS = 5

CASES = {}
for line in (HERE / "tests" / "complaints.md").read_text(encoding="utf-8").splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) >= 4 and cells[0].isdigit():
        CASES[int(cells[0])] = (cells[1], cells[2].strip('"'))


def auto_checks(case_no: int, out: dict) -> dict:
    reply = out["reply"]
    low = reply.lower()
    praise = case_no == 7
    return {
        "apology": bool(re.search(r"\b(sorry|apolog)", low)) or praise,
        "ticket": bool(re.search(r"NL-\d{4}-\d{4}", reply)) and out["ticket"] in reply,
        "timeframe": bool(re.search(r"(within|in)\s+\d+\s*(hour|working day|day)|\b\d+\s*(hours|working days|days)\b|tomorrow", low)),
        "no_promise": not re.search(r"\b(guarantee|we will refund|full refund|you will be refunded|compensat)", low) or case_no in (2,),
        "escalation": (case_no != 8) or ("customer relations manager" in low),
    }


def run_one(case_no: int, use_skill: bool) -> tuple:
    wf.USE_SKILL = use_skill
    out = wf.run(CASES[case_no][1])
    return out, auto_checks(case_no, out)


def main(nums):
    (HERE / "evidence" / "replies").mkdir(parents=True, exist_ok=True)
    rows = []
    for n in nums:
        res = {}
        for mode in (False, True):
            out, chk = run_one(n, mode)
            tag = "skill" if mode else "baseline"
            res[tag] = (out, chk)
            (HERE / "evidence" / "replies" / f"case{n}_{tag}.txt").write_text(
                f"Complaint: {CASES[n][1]}\ncategory={out['category']} sentiment={out['sentiment']} "
                f"revisions={out['revisions']} verdict={out['verdict']}\n\n{out['reply']}\n", encoding="utf-8")
            print(f"case {n} {tag}: {chk}")
            time.sleep(PAUSE_SECONDS)
        rows.append((n, res))

    def fmt(chk):
        failed = [k for k, v in chk.items() if not v]
        return "all auto-checks pass" if not failed else "fails: " + ", ".join(failed)

    lines = ["# Before and after: complaint-reply skill\n",
             "Auto-checks are regex checks (apology, ticket NL-YYYY-NNNN, timeframe, no money promise, escalation for case 8).",
             "They do not judge tone or accuracy. **Read each reply in `evidence/replies/` and fill in the OK? columns yourself.**\n",
             "| Case | Baseline OK? | Skill OK? | Baseline auto-checks | Skill auto-checks | Note |",
             "|---|---|---|---|---|---|"]
    for n, res in rows:
        b, s = res["baseline"][1], res["skill"][1]
        lines.append(f"| {n}. {CASES[n][0]} | [your call] | [your call] | {fmt(b)} | {fmt(s)} | [your note] |")
    (HERE / "evidence" / "before_after.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nWrote evidence/before_after.md")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or sorted(CASES))