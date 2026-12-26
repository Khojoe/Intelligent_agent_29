"""Lab 6: stubs for every action in spec.md. Fake return data, fictional patient only.

Each function matches the Actions table in spec.md (name, parameters, side effects).
Replace the bodies with real data access later; the signatures should not change.
"""
from __future__ import annotations

EMERGENCY_PHRASES = ["chest pain", "chest tight", "can't breathe", "cannot breathe", "difficulty breathing",
                     "severe bleeding", "unconscious", "fainted", "seizure", "stroke", "heavy bleeding"]


def find_patient(phone: str, date_of_birth: str) -> dict | None:
    """Look up a patient in patient_register by phone and date of birth. Read only.
    Returns {'patient_id', 'name'} or None when there is no match."""
    if phone == "0240000001" and date_of_birth == "1999-04-12":
        return {"patient_id": "P-1001", "name": "Ama Test"}
    return None


def screen_symptoms(message: str) -> dict:
    """Check a patient message for emergency symptoms. Read only; runs on every message.
    A keyword safety net: the model must also watch for symptoms described in other words."""
    text = message.lower()
    for phrase in EMERGENCY_PHRASES:
        if phrase in text:
            return {"emergency": True, "matched": phrase}
    return {"emergency": False, "matched": None}


def check_availability(doctor: str, date: str) -> list[str]:
    """Return the free appointment times for one doctor on one date. Read only."""
    if doctor == "Dr Mensah" and date == "2026-12-29":
        return ["09:00", "10:30"]
    return []


def book_slot(patient_id: str, doctor: str, date: str, time: str) -> dict:
    """Create an appointment and remove the slot from doctor_schedule.
    Side effects: writes appointments and doctor_schedule. Patient must confirm in chat first.
    Returns {'ok': True, 'appointment_id'} or {'ok': False, 'error': 'slot taken'}."""
    if time in check_availability(doctor, date):
        return {"ok": True, "appointment_id": "A-5001", "doctor": doctor, "date": date, "time": time}
    return {"ok": False, "error": "slot taken"}


def reschedule_appointment(appointment_id: str, new_date: str, new_time: str) -> dict:
    """Move an appointment and free the old slot. Patient must confirm in chat first."""
    return {"ok": True, "appointment_id": appointment_id, "date": new_date, "time": new_time}


def cancel_appointment(appointment_id: str) -> dict:
    """Cancel an appointment and free its slot. Patient must confirm in chat first."""
    return {"ok": True, "appointment_id": appointment_id, "status": "cancelled"}


def send_confirmation(patient_id: str, appointment_id: str) -> bool:
    """Send an SMS confirmation to the patient. Side effect: writes sms_outbox. Returns True if sent."""
    return True


def direct_to_emergency(reason: str) -> str:
    """Return the emergency instruction to show the patient and write an incident_log entry.
    No approval: it must be immediate."""
    return ("This may be an emergency. Please call 112 or 193 now, or go to the nearest emergency "
            "department. Do not wait for an appointment.")


def hand_to_staff(patient_id: str | None, reason: str) -> str:
    """Create a ticket for a human staff member (patient_id may be None when unknown). Returns the ticket id."""
    return "T-9001"