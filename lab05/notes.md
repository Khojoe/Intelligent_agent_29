# Lab 5 notes: what this assistant must never store

The assistant's long-term memory (`memory.json`) keeps only a preferred language and a preferred clinic branch for a demo user id. It must never store:

1. **Diagnoses, symptoms or test results.** These are health data, which Ghana's Data Protection Act, 2012 (Act 843) treats as special personal data that needs a clear purpose and the person's consent; the help desk does not need them to answer opening-hours questions.
2. **NHIS numbers, Ghana Card numbers or phone numbers.** They identify a person and could be used to impersonate or contact them. The assistant only explains how NHIS works; it never needs the number.
3. **Names and any other personal details a patient mentions in chat.** Store only what is needed (data minimisation), only with consent, and only for the stated purpose. The code enforces this with an allow-list (`preferred_language`, `preferred_branch`); any other key is refused.
