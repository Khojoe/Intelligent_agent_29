"""Wednesday tuning task: re-ingest at chunk sizes 250, 500 and 1000 and re-run the ten questions.

Run from inside lab05/:   python chunking.py
Writes evidence/chunking.md. It uses separate databases (db_250, db_500, db_1000), so your
main db/ is not touched. Then write two or three lines of your own under the table.
"""
import time
from pathlib import Path

import run_questions as rq
from ingest import get_collection, ingest, load_docs, make_chunks

HERE = Path(__file__).parent
SIZES = [250, 500, 1000]


def main():
    summary, detail = [], []
    for size in SIZES:
        overlap = size // 5
        path = str(HERE / f"db_{size}")
        print(f"\n=== chunk size {size}, overlap {overlap}")
        ingest(size, overlap, path=path)
        col = get_collection(path)
        results = rq.run_all(collection=col)
        answerable = [r for r in results if r["sources"]]
        unanswerable = [r for r in results if not r["sources"]]
        good = sum(1 for r in answerable if r["auto"].startswith("cites"))
        refused = sum(1 for r in unanswerable if r["auto"].startswith("refused"))
        n_chunks = len(make_chunks(load_docs(), size, overlap))
        summary.append(f"| {size} | {overlap} | {n_chunks} | {good} of {len(answerable)} | {refused} of {len(unanswerable)} |")
        for r in results:
            detail.append(f"| {size} | {r['n']} | {r['auto']} | {', '.join(r['retrieved'])} |")
        time.sleep(5)
    lines = ["# Effect of chunk size\n",
             "| Chunk size | Overlap | Chunks | Answerable questions that cite the expected source(s) | Unanswerable questions refused |",
             "|---|---|---|---|---|", *summary, "",
             "## Per question", "", "| Chunk size | Question | Auto-check | Retrieved from |", "|---|---|---|---|", *detail, "",
             "## What I observed", "", "[Write 2 or 3 lines of your own: which questions changed, and why.]"]
    (HERE / "evidence" / "chunking.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nWrote evidence/chunking.md")


if __name__ == "__main__":
    main()