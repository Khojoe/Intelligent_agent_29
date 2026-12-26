# Lab 6: Prometheus System Specification for AI Agents: Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

> These are draft answers. Rewrite them in your own words before you submit.

## Q1. Name the three Prometheus phases and one artefact from each.

_Your answer:_ (1) System specification, what the system must do: the goal hierarchy (also scenarios and the interface). (2) Architectural design, which agents exist and how they interact: the system overview diagram (also agent descriptors and interaction diagrams). (3) Detailed design, what is inside each agent: the plans and capabilities of an agent.

## Q2. Rewrite "Booking screen" as a goal.

_Your answer:_ "The patient has a confirmed slot with the doctor they asked for." A screen is one way to reach an outcome. A goal states the outcome, so it still holds when the booking happens in a chat, over SMS or on a phone call.

## Q3. Which question do you ask to move down a goal hierarchy, and which to move up?

_Your answer:_ Down: "How will this be achieved?" which gives the subgoals. Up: "Why is this needed?" which checks that a goal serves a parent goal. For example, "Stop the booking flow" exists because safety outranks booking.

## Q4. Why must "patient mentions chest pain" appear as a scenario, not just a rule in the prompt?

_Your answer:_ A rule in the prompt is an instruction the model may follow or may not. A scenario forces the team to write the exact steps (screen, stop the booking, direct to emergency care, tell staff), the variations ("it is probably nothing", other wording) and a test with an expected trace. It can then be checked by running it, and it shows that a code-level safety check is needed in addition to the prompt, because a safety rule that only the model enforces can silently fail.
