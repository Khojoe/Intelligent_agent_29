"""Run the six Lab 3 questions through the MCP client, logging every tool call.
Edit QUESTIONS to match your own stock. Usage: python run_questions.py [numbers]
"""
import asyncio, sys
from contextlib import AsyncExitStack
import client_agent as ca

QUESTIONS = {
    1: "Do we have amoxicillin 500mg in stock?",
    2: "What is the price of 3 packs of paracetamol 500mg?",
    3: "Which items expire in the next 60 days?",
    4: "Search for anything containing 'cillin'.",
    5: "Sell 2 packs of paracetamol 500mg.",
    6: "Sell 99999 packs of paracetamol 500mg.",
}
PAUSE_SECONDS = 30

async def main(nums):
    async with AsyncExitStack() as stack:
        session, schemas, _ = await ca.open_session(stack)
        for i, n in enumerate(nums):
            print(f"\n=== Question {n}: {QUESTIONS[n]}")
            print(await ca.answer(session, schemas, QUESTIONS[n], question_id=n))
            if i < len(nums) - 1:
                await asyncio.sleep(PAUSE_SECONDS)

if __name__ == "__main__":
    asyncio.run(main([int(a) for a in sys.argv[1:]] or sorted(QUESTIONS)))