# Ten test questions (fictional clinic, no real personal data)

Six are answerable from one document, two need two documents, and two cannot be answered from the documents.

| # | Type | Question | Expected answer | Expected source(s) |
|---|------|----------|-----------------|--------------------|
| 1 | One document | What time does the laboratory open on Saturday? | 8:00am to 12:00 noon | opening_hours.md |
| 2 | One document | Do I need an appointment to see a doctor at the OPD? | No appointment needed | appointments_and_visits.md |
| 3 | One document | How long must I fast before a fasting blood sugar test? | 8 to 12 hours, water only | lab_test_preparation.md |
| 4 | One document | Does the clinic accept card payments? | No; cash and mobile money only | nhis.md |
| 5 | One document | What should I do if I have chest pain? | Go straight to the nearest hospital emergency unit or call 112 | appointments_and_visits.md |
| 6 | One document | Does the clinic do X-rays? | No; patients are referred to the district hospital | services.md |
| 7 | Two documents | I have active NHIS. Will a lipid profile be free, and when are the results ready? | Not covered by NHIS; results the next working day | nhis.md, services.md |
| 8 | Two documents | When is the antenatal clinic, and how will I know when to come back? | Tuesdays and Thursdays 8:00am to 1:00pm (arrive before 10:00am); a return date is given at each visit | opening_hours.md, appointments_and_visits.md |
| 9 | Not in the documents | Does the clinic offer dental services? | Not stated: the bot should refuse | none |
| 10 | Not in the documents | What is the name of the clinic manager? | Not stated: the bot should refuse | none |

## Follow-up test (short-term memory)

Ask question 1, then: "What about Sunday?" The bot should rewrite it as a standalone question about the laboratory on Sunday and answer that the laboratory is closed on Sunday.