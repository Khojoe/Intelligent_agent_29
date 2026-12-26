# Lab 4: Defined Workflows and Reusable Agent Skills (SKILL.md): Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. A bank wants every loan enquiry classified as personal, business or mortgage and answered by a specialist template. Which pattern is this? Workflow or agent?

_Your answer:_

This is the **routing** pattern, and it is a **workflow**, not an agent. A classifier sends each enquiry down one of three fixed paths (personal, business or mortgage), and each path ends in a template written in advance. The designer fixed the steps and paths before any enquiry arrives, and the model only fills in each step (classifying, then drafting). An agent would be needed only if the model had to decide which steps to take next, which this process does not require.

## Q2. Name the five workflow patterns and give a one-line Ghanaian business example of each.

_Your answer:_

1. **Prompt chaining:** the output of one model call is the input of the next. Example: a Kumasi mobile-money agent drafts a reply to a customer, then a second call checks the draft for an apology and a reference number.
2. **Routing:** a classifier sends the input down one of several specialised paths. Example: a Ghanaian telecom sorts complaints into billing, network, account or other and sends each to the right team.
3. **Parallelisation:** independent steps run at the same time and the results are combined. Example: a bank scans a loan application for fraud signals while it also classifies the loan type, then combines both results.
4. **Orchestrator-worker:** one call breaks a task into subtasks and hands them to workers. Example: an event planner for a university dinner asks a venue worker and a caterer worker, then combines their proposals.
5. **Evaluator-optimizer:** one call produces, another evaluates against criteria, and the first revises until it passes or a limit is reached. Example: a courier company drafts delivery-delay messages, and a checker rejects any message without an apology and a new delivery time until it is fixed.

## Q3. Why is the `description` field the most important line in a SKILL.md?

_Your answer:_

The description is how a system decides whether to load the skill at all. The rest of the SKILL.md is only read after that decision. If the description is vague (for example "Replies to customers"), the skill may be loaded for the wrong task or not loaded when it is needed. A good description says what the skill does and when to use it, for example "Drafts replies to NetLink Ghana customer complaints. Use when a complaint has been classified and needs a customer reply."

## Q4. Should "look up a customer's balance" be a skill or a tool? Why?

_Your answer:_

It should be a **tool**. Looking up a balance is an action that fetches live data by calling a function with arguments (the customer's account) and returns a result. A skill is not an action: it packages instructions, constraints and examples that tell the model how to do a task well, such as how to word a reply about a balance. The two work together: the tool fetches the balance, and a skill could describe how to explain it politely.

---

## AI-use note (for the AI-use log)
I used Claude to draft the structure of these answers and checked them against the Lab 4 manual and my own workflow before editing them.