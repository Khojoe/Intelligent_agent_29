# Lab 5: Beliefs and Memory: Retrieval (RAG): Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. Name the three sources of an LLM agent's beliefs and say which one can be wrong without anyone noticing.

_Your answer:_

The three sources are (1) what the model learned in training, (2) what is in the current conversation (short-term memory), and (3) what the agent looks up or stored earlier (retrieved chunks and long-term memory). The one that can be wrong without anyone noticing is **training knowledge**: it is fixed, it may be out of date, and the model states it as confidently as anything else. The conversation and retrieved text can be checked because we can see them.

## Q2. Why do we use overlap when splitting text into chunks?

_Your answer:_

So that a sentence or an idea is not cut in half at a chunk boundary. With an overlap of 100 characters, the end of one chunk is repeated at the start of the next, so text that crosses the boundary stays whole in at least one chunk and can still be retrieved with its meaning.

## Q3. The agent answers "The lab opens at 7am on Saturday" but no document says so. What is this failure called, and name two ways to reduce it.

_Your answer:_

This is **hallucination**: the answer is not grounded in the retrieved text. Two ways to reduce it: (1) tell the model to answer only from the retrieved context, cite the source file for every fact, and reply with a fixed refusal when the answer is not there; (2) add a relevance threshold so that if the best chunk is too far from the question, the agent refuses without calling the model. Testing with questions that cannot be answered from the documents also checks that the refusal works.

## Q4. Why must "What about Sunday?" be rewritten before retrieval?

_Your answer:_

Because retrieval works on one question at a time and "What about Sunday?" has no subject on its own: the vector store cannot know we mean the laboratory opening time. The agent first uses the conversation history to rewrite it as a standalone question ("What time does the laboratory open on Sunday?"), then retrieves with that. Without the rewrite it retrieves poorly.

---

## AI-use note (for the AI-use log)
I used Claude to draft the structure of these answers and checked them against the Lab 5 manual and my own runs before editing them.