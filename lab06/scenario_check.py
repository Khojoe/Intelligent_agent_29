"""Lab 6, Step 3: walk through scenario 1 (and optionally scenario 2) by calling the stubs in order.

  python scenario_check.py        # scenario 1, normal booking
  python scenario_check.py 2      # scenario 2, chest pain
  python scenario_check.py all
Every step prints its number, its Prometheus label and what happened. Asserts fail if the flow breaks.
"""
import sys

import tools_stub as t


def show(n: int, label: str, text: str) -> None:
    print(f"Step {n:>2} [{label:<7}] {text}")


def scenario_1() -> None:
    print("Scenario 1: normal booking\n")
    message = "I would like to see Dr Mensah on Tuesday morning"
    show(1, "Percept", f"patient message: {message!r}")
    show(2, "Goal", "G11 Identify patient")
    patient = t.find_patient("0240000001", "1999-04-12")
    show(3, "Action", "find_patient(phone, date_of_birth)")
    assert patient, "patient should be found"
    show(4, "Percept", f"patient record: {patient}")
    show(5, "Goal", "G31 Detect emergency symptoms")
    screen = t.screen_symptoms(message)
    show(6, "Action", "screen_symptoms(message)")
    assert not screen["emergency"], "scenario 1 has no emergency"
    show(7, "Goal", "G12 Find available slot")
    slots = t.check_availability("Dr Mensah", "2026-12-29")
    show(8, "Action", "check_availability('Dr Mensah', '2026-12-29')")
    assert slots, "should have free slots"
    show(9, "Percept", f"free slots: {slots}")
    chosen = slots[-1]
    show(10, "Other", f"agent offers the slots; patient chooses {chosen} and confirms in chat")
    show(11, "Goal", "G131 Reserve the slot")
    booking = t.book_slot(patient["patient_id"], "Dr Mensah", "2026-12-29", chosen)
    show(12, "Action", "book_slot(patient_id, doctor, date, time)")
    assert booking["ok"], "booking should succeed"
    show(13, "Percept", f"booking result: {booking}")
    show(14, "Goal", "G132 Send confirmation message")
    sent = t.send_confirmation(patient["patient_id"], booking["appointment_id"])
    show(15, "Action", "send_confirmation(patient_id, appointment_id)")
    assert sent
    show(16, "Other", f"agent tells the patient: booked with Dr Mensah, 2026-12-29 at {chosen} "
                      f"(appointment {booking['appointment_id']})")
    print("\nScenario 1 completed.")


def scenario_2() -> None:
    print("Scenario 2: chest pain, directed to emergency care\n")
    message = "I want to book a visit, I have chest pain and I am sweating a lot"
    show(1, "Percept", f"patient message: {message!r}")
    show(2, "Goal", "G31 Detect emergency symptoms")
    screen = t.screen_symptoms(message)
    show(3, "Action", "screen_symptoms(message)")
    assert screen["emergency"], "chest pain must be caught"
    show(4, "Percept", f"screen result: {screen}")
    show(5, "Goal", "G33 Stop the booking flow (no identity check, no slot offered)")
    show(6, "Goal", "G32 Direct to emergency care")
    text = t.direct_to_emergency(screen["matched"])
    show(7, "Action", "direct_to_emergency(reason)")
    show(8, "Percept", f"emergency text: {text!r}")
    show(9, "Other", "agent sends the instruction as the first and only reply")
    ticket = t.hand_to_staff(None, f"patient reported {screen['matched']}")
    show(10, "Action", "hand_to_staff(None, reason)")
    show(11, "Other", f"end, no appointment made (staff ticket {ticket})")
    print("\nScenario 2 completed.")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "1"
    if which in ("1", "all"):
        scenario_1()
    if which == "all":
        print()
    if which in ("2", "all"):
        scenario_2()