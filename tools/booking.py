from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4
from typing import Any, Dict, List


PEAK_HOUR_BLOCKS = {
    "rest_106": {"19:00", "19:30"},
    "rest_102": {"20:00"},
}


def check_availability(restaurant: Dict[str, Any], reservation_time: str, party_size: int) -> Dict[str, Any]:
    requested_dt = datetime.fromisoformat(reservation_time)
    requested_label = requested_dt.strftime("%H:%M")
    opening_time = restaurant["opening_hour"]
    closing_time = restaurant["closing_hour"]

    if party_size not in restaurant["available_party_sizes"]:
        return {
            "is_available": False,
            "requested_slot": reservation_time,
            "reason": f"Party size {party_size} is not supported by {restaurant['name']}.",
            "alternatives": [],
        }

    if not (opening_time <= requested_dt.hour < closing_time):
        alternatives = _generate_alternative_slots(requested_dt, opening_time, closing_time)
        return {
            "is_available": False,
            "requested_slot": reservation_time,
            "reason": "Requested time is outside restaurant operating hours.",
            "alternatives": alternatives,
        }

    blocked_slots = PEAK_HOUR_BLOCKS.get(restaurant["restaurant_id"], set())
    if requested_label in blocked_slots:
        alternatives = _generate_peak_hour_alternatives(requested_dt, opening_time, closing_time)
        return {
            "is_available": False,
            "requested_slot": reservation_time,
            "reason": "Requested slot is fully booked.",
            "alternatives": alternatives,
        }

    return {
        "is_available": True,
        "requested_slot": reservation_time,
        "confirmed_slot": reservation_time,
        "party_size": party_size,
    }


def create_booking(
    restaurant: Dict[str, Any],
    reservation_time: str,
    party_size: int,
    customer_name: str,
) -> Dict[str, Any]:
    confirmation_code = f"BOOK-{uuid4().hex[:8].upper()}"
    return {
        "status": "confirmed",
        "confirmation_code": confirmation_code,
        "restaurant_id": restaurant["restaurant_id"],
        "restaurant_name": restaurant["name"],
        "reservation_time": reservation_time,
        "party_size": party_size,
        "customer_name": customer_name,
    }


def schedule_followup(booking_reference: str, send_at: str, channel: str = "email") -> Dict[str, Any]:
    return {
        "status": "scheduled",
        "booking_reference": booking_reference,
        "channel": channel,
        "send_at": send_at,
        "message": "Booking confirmation follow-up has been queued.",
    }


def _generate_alternative_slots(requested_dt: datetime, opening_hour: int, closing_hour: int) -> List[str]:
    alternatives: List[str] = []
    start_dt = requested_dt.replace(hour=opening_hour, minute=0)

    for offset in range(0, 6):
        candidate = start_dt + timedelta(minutes=30 * offset)
        if candidate.hour < closing_hour:
            alternatives.append(candidate.isoformat())
    return alternatives[:3]


def _generate_peak_hour_alternatives(requested_dt: datetime, opening_hour: int, closing_hour: int) -> List[str]:
    alternatives: List[str] = []
    for minute_offset in (-60, -30, 30, 60):
        candidate = requested_dt + timedelta(minutes=minute_offset)
        if opening_hour <= candidate.hour < closing_hour:
            alternatives.append(candidate.isoformat())
    return alternatives[:3]

