# Lab 3 Concept Check

Student: Immanuel Oheneba Debe (22243130)

## Q1. One advantage and one disadvantage of native function calling compared with the Lab 2 text protocol

**Advantage.** The model returns a structured tool call (a tool name plus JSON arguments) and the provider checks it against the tool's schema. I do not need a regular expression to find "Action:" and "Action Input:" in free text. In Lab 2 the parser was one of the things that broke; in Lab 3 the call arrives in `tool_calls` already separated into name and arguments.

**Disadvantage.** It depends on the model and provider supporting it. In Lab 2 the same model (Groq gpt-oss-20b) kept clashing with my text protocol because it was trained to call tools natively, which caused `tool_use_failed` and `output_parse_failed` errors. With native calling the format is fixed by the provider, so I cannot easily see or control the exact text the model produced, and a model without good tool training would not work at all.

## Q2. Tool versus resource, with a pharmacy example

A **tool** is something the model decides to call and that performs an action or a computation with arguments, for example `quote_price(item, qty)` or `record_sale(item, qty)`. A **resource** is read-only data that the application exposes by address for the host to load as context, for example the whole stock list or a "pricing policy" document. The model does not "run" a resource. In my pharmacy server, searching for one medicine is best as a tool, because the model must pass an argument and gets back only the matching rows. The full stock CSV could be a resource, but sending all of it into the context on every question would waste tokens.

## Q3. Why does `record_sale` check the quantity even though the prompt already says not to oversell?

A prompt rule is only a request. The model may ignore it, misread the question, or be manipulated, and then the write tool would reduce real stock. The check in `record_sale` is code, so it runs every time and cannot be talked out of. My Question 6 shows this: I asked to sell 99999 packs, and the tool refused with "only 148 in stock", leaving the data unchanged. Safety for actions that change real data should live in the actuator, not in the model's instructions.

## Q4. Which messages in the worked example are percepts?

The percepts are the messages that come back **from the environment**: the tool results (the `tool` role messages), such as the JSON returned by `check_stock` listing the quantity, price and expiry. The user's question is also an input the agent senses. The assistant's own tool call (the `tool_calls` message) is not a percept; it is the agent's **action**. The final text answer is also an action, because it acts on the user.

---

## AI-use note (for the AI-use log)
I used Claude to draft the structure of these answers; I checked each against my own Lab 3 runs (Q6 oversale refusal, and the ORS/abbreviation failure) and edited the wording.