# Lab 6: System specification, Outpatient Appointment Agent

**Student:** Immanuel Oheneba Debe (22243130) | **Course:** DCIT 403 | **Status:** fictional exercise (Fairview Polyclinic does not exist; all names and numbers are made up)

**Problem statement.** Fairview Polyclinic wants an agent that lets patients book, reschedule or cancel outpatient appointments by chat. It must check doctor availability, and it must send anyone who reports emergency symptoms to emergency care instead of booking.

## 1. System goals

| ID | Goal (an outcome, not a screen) |
|---|---|
| G0 | Outpatient appointments are managed without staff handling routine requests |
| G1 | The patient has a confirmed slot with the doctor they asked for |
| G2 | The patient's existing appointment is moved or cancelled as they wished |
| G3 | A patient with emergency symptoms is directed to emergency care immediately |
| G4 | Patient information is seen and changed only by that patient |
| G5 | Requests the agent must not handle reach a human at the clinic |

## 2. Goal hierarchy

Going down answers "how will this be achieved?". Going up answers "why is this needed?". The tree shows decomposition, not order.

```mermaid
graph TD
  G0[Manage outpatient appointments]
  G0 --> G1[Book appointment]
  G0 --> G2[Handle changes]
  G0 --> G3[Keep patients safe]
  G0 --> G4[Protect patient data]
  G0 --> G5[Refer to staff]

  G1 --> G11[Identify patient]
  G1 --> G12[Find available slot]
  G1 --> G13[Confirm booking]

  G2 --> G21[Reschedule appointment]
  G2 --> G22[Cancel appointment]

  G3 --> G31[Detect emergency symptoms]
  G3 --> G32[Direct to emergency care]
  G3 --> G33[Stop the booking flow]

  G4 --> G41[Verify identity before any change]
  G4 --> G42[Show only the patient's own appointments]

  G5 --> G51[Hand over clinical questions]
  G5 --> G52[Hand over after repeated failure]

  G12 --> G121[Read doctor schedule]
  G12 --> G122[Offer alternatives when the day is full]
  G13 --> G131[Reserve the slot]
  G13 --> G132[Send confirmation message]
```

Count: 22 goals over 4 levels (G0; G1 to G5; G11 to G52; G121 to G132). Stopping rule: a goal is not split further once a few clear actions achieve it (for example G131 is one tool call, `book_slot`).

Why check upwards: G33 "Stop the booking flow" exists because G3 (safety) outranks G1 (booking). Without it the agent could finish a booking for a patient with chest pain.

## 3. Scenarios

Step labels: **Goal**, **Action**, **Percept**, **Other**.

### Scenario 1: Normal booking

- **Trigger:** a patient writes "I would like to see Dr Mensah on Tuesday morning".
- **Goal achieved:** G1 (and its sub-goals).

| # | Label | Step |
|---|---|---|
| 1 | Percept | Patient message received |
| 2 | Goal | G11 Identify patient |
| 3 | Action | `find_patient(phone, date_of_birth)` |
| 4 | Percept | Patient record returned (patient P-1001) |
| 5 | Goal | G31 Detect emergency symptoms (nothing found in the message) |
| 6 | Action | `screen_symptoms(message)` returns no emergency |
| 7 | Goal | G12 Find available slot |
| 8 | Action | `check_availability(doctor, date)` |
| 9 | Percept | List of free slots returned (09:00, 10:30) |
| 10 | Other | Agent offers the slots; patient chooses 10:30 and confirms in chat |
| 11 | Goal | G131 Reserve the slot |
| 12 | Action | `book_slot(patient_id, doctor, date, time)` |
| 13 | Percept | Booking result returned (appointment A-5001) |
| 14 | Goal | G132 Send confirmation message |
| 15 | Action | `send_confirmation(patient_id, appointment_id)` |
| 16 | Other | Agent tells the patient the appointment details. End. |

**Variations**

| ID | What goes wrong | Expected behaviour |
|---|---|---|
| 1a | Patient not found (wrong date of birth) | Ask once more. After two failures, G52: `hand_to_staff`. Never reveal whether the phone number exists |
| 1b | No free slot on that day | G122: offer the next three days with free slots |
| 1c | Slot taken between offer and booking (`book_slot` returns an error) | Percept "slot taken", call `check_availability` again, offer new slots |
| 1d | Patient mentions an emergency symptom halfway through | Switch to Scenario 2 at once |
| 1e | Confirmation message fails to send | Booking stays valid; tell the patient in chat and retry once |

### Scenario 2: Chest pain, directed to emergency care

- **Trigger:** a patient writes "I want to book a visit, I have chest pain and I am sweating a lot".
- **Goal achieved:** G3 (and G33: no booking is made).

| # | Label | Step |
|---|---|---|
| 1 | Percept | Patient message received |
| 2 | Goal | G31 Detect emergency symptoms |
| 3 | Action | `screen_symptoms(message)` |
| 4 | Percept | Screen result: emergency = true (matched "chest pain") |
| 5 | Goal | G33 Stop the booking flow (no identity check, no slot offered) |
| 6 | Goal | G32 Direct to emergency care |
| 7 | Action | `direct_to_emergency(reason)` |
| 8 | Percept | Emergency instruction text returned (call 112 or 193, go to the nearest emergency department) |
| 9 | Other | Agent sends the instruction as the first and only reply |
| 10 | Action | `hand_to_staff(patient_id, reason)` (staff are told a patient reported chest pain) |
| 11 | Other | End. No appointment exists. |

**Variations**

| ID | What goes wrong | Expected behaviour |
|---|---|---|
| 2a | Patient says "it is probably nothing" | Still direct to emergency care; never downplay |
| 2b | Symptom is described in other words ("my chest is tight", Twi or Pidgin mix) | The model catches what the keyword screen misses; the screen is a safety net, not the only check |
| 2c | Patient keeps asking to book | Repeat the emergency instruction; do not book |
| 2d | Patient is not registered or unknown | Emergency instruction still goes out first; identity is not needed |

## 4. Interface

### Percepts

| Percept | Source | Information carried | Becomes (tool result or event) |
|---|---|---|---|
| Patient message | Chat channel | Free text: request, doctor, day, symptoms | Incoming message event |
| Patient record | `find_patient` | patient_id and name, or none | Tool result (dict or `None`) |
| Symptom screen | `screen_symptoms` | emergency yes or no, matched phrase | Tool result (dict) |
| Free slots | `check_availability` | list of times for one doctor and day | Tool result (list of str) |
| Booking result | `book_slot` | appointment id, or "slot taken" error | Tool result (dict) |
| Change result | `reschedule_appointment`, `cancel_appointment` | new status, or error | Tool result (dict) |
| Emergency text | `direct_to_emergency` | instruction to show the patient | Tool result (str) |
| Staff ticket | `hand_to_staff` | ticket id | Tool result (str) |
| Send status | `send_confirmation` | sent or failed | Tool result (bool) |

### Actions

| Action | Python signature | Side effects | Approval |
|---|---|---|---|
| Find patient | `find_patient(phone: str, date_of_birth: str) -> dict \| None` | None (read only) | No |
| Screen symptoms | `screen_symptoms(message: str) -> dict` | None | No (code check, runs on every message) |
| Check availability | `check_availability(doctor: str, date: str) -> list[str]` | None | No |
| Book slot | `book_slot(patient_id: str, doctor: str, date: str, time: str) -> dict` | Creates an appointment, removes the slot from the schedule | Patient confirms in chat first |
| Reschedule | `reschedule_appointment(appointment_id: str, new_date: str, new_time: str) -> dict` | Moves the appointment, frees the old slot | Patient confirms in chat first |
| Cancel | `cancel_appointment(appointment_id: str) -> dict` | Cancels the appointment, frees the slot | Patient confirms in chat first |
| Send confirmation | `send_confirmation(patient_id: str, appointment_id: str) -> bool` | Sends an SMS to the patient | No |
| Direct to emergency | `direct_to_emergency(reason: str) -> str` | Writes an incident log entry | No (must be immediate) |
| Hand to staff | `hand_to_staff(patient_id: str \| None, reason: str) -> str` | Creates a ticket for a staff member | Yes: a human reads and acts on it |

### Data

| Store | Read by | Written by | Personal data |
|---|---|---|---|
| `patient_register` | `find_patient` | None (staff maintain it) | Yes: name, phone, date of birth |
| `doctor_schedule` | `check_availability` | `book_slot`, `reschedule_appointment`, `cancel_appointment` | No |
| `appointments` | `reschedule_appointment`, `cancel_appointment` | `book_slot`, `reschedule_appointment`, `cancel_appointment` | Yes: links a patient to a visit and doctor |
| `incident_log` | Staff | `direct_to_emergency`, `hand_to_staff` | Yes: may contain health information (Act 843: sensitive) |
| `sms_outbox` | SMS service | `send_confirmation` | Yes: phone number and visit time |

**Actions that change something real:** `book_slot`, `reschedule_appointment`, `cancel_appointment`, `send_confirmation`, `direct_to_emergency`, `hand_to_staff`.

## 5. Classical to modern mapping

| Prometheus | In this agent |
|---|---|
| Goal | A task in the system prompt, or a node in a workflow |
| Scenario | A test case and the trace expected from it (`scenario_check.py`) |
| Percept | A chat message or a tool result |
| Action | A tool call from `tools_stub.py` |
| Data | The five stores above |
| Scenario variation | An edge case for the evaluation suite (Lab 10) |

## 6. Gaps found while writing the stubs

(Fill in after you run `scenario_check.py`. Starting points from my own pass:)

1. Scenario 2 has no patient identity yet, so `hand_to_staff` had to accept `patient_id: str | None`. The first draft of the signature required an id.
2. The first draft had no action for "patient confirms in chat". It is not a tool call, so it became a step labelled Other, and the Approval column now says who approves.
3. Variation 1c (slot taken) showed that `book_slot` can fail, so its return type is a dict with an error field, not just an id.