from __future__ import annotations

from typing import Any, Dict, List, Optional


MOCK_RESTAURANTS: List[Dict[str, Any]] = [
    {
        "restaurant_id": "rest_101",
        "name": "Saffron Table",
        "city": "Bengaluru",
        "cuisine": "Indian",
        "rating": 4.7,
        "average_cost_for_two": 1800,
        "available_party_sizes": [2, 4, 6],
        "opening_hour": 12,
        "closing_hour": 23,
        "tags": ["family dining", "north indian", "fine dining"],
    },
    {
        "restaurant_id": "rest_102",
        "name": "Olive & Oak Bistro",
        "city": "Mumbai",
        "cuisine": "Continental",
        "rating": 4.8,
        "average_cost_for_two": 2400,
        "available_party_sizes": [2, 4],
        "opening_hour": 11,
        "closing_hour": 22,
        "tags": ["date night", "european", "premium"],
    },
    {
        "restaurant_id": "rest_103",
        "name": "Spice Route Grill",
        "city": "Delhi",
        "cuisine": "Indian",
        "rating": 4.5,
        "average_cost_for_two": 1600,
        "available_party_sizes": [2, 4, 8],
        "opening_hour": 12,
        "closing_hour": 23,
        "tags": ["casual", "kebabs", "group dining"],
    },
    {
        "restaurant_id": "rest_104",
        "name": "Bluefin Sushi Bar",
        "city": "Bengaluru",
        "cuisine": "Japanese",
        "rating": 4.6,
        "average_cost_for_two": 2600,
        "available_party_sizes": [2, 4],
        "opening_hour": 13,
        "closing_hour": 22,
        "tags": ["sushi", "premium", "quiet"],
    },
    {
        "restaurant_id": "rest_105",
        "name": "Garden Terrace Cafe",
        "city": "Hyderabad",
        "cuisine": "Cafe",
        "rating": 4.4,
        "average_cost_for_two": 1200,
        "available_party_sizes": [2, 4, 6],
        "opening_hour": 9,
        "closing_hour": 22,
        "tags": ["open air", "breakfast", "coffee"],
    },
    {
        "restaurant_id": "rest_106",
        "name": "The Table House",
        "city": "Bengaluru",
        "cuisine": "Multi-cuisine",
        "rating": 4.9,
        "average_cost_for_two": 2200,
        "available_party_sizes": [2, 4, 6, 8],
        "opening_hour": 11,
        "closing_hour": 23,
        "tags": ["business meals", "multi cuisine", "highly rated"],
    },
]


def search_restaurants(
    query: str,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    party_size: int = 2,
) -> List[Dict[str, Any]]:
    query_tokens = {token.strip().lower() for token in query.split() if token.strip()}
    results: List[Dict[str, Any]] = []

    for restaurant in MOCK_RESTAURANTS:
        if city and restaurant["city"].lower() != city.lower():
            continue
        if cuisine and restaurant["cuisine"].lower() != cuisine.lower():
            continue
        if party_size not in restaurant["available_party_sizes"]:
            continue

        searchable_terms = {
            restaurant["name"].lower(),
            restaurant["city"].lower(),
            restaurant["cuisine"].lower(),
            *[tag.lower() for tag in restaurant["tags"]],
        }
        score = len(query_tokens.intersection(set(" ".join(searchable_terms).split())))
        enriched = dict(restaurant)
        enriched["match_score"] = score
        results.append(enriched)

    return sorted(results, key=lambda item: (item["match_score"], item["rating"]), reverse=True)


def get_restaurant_details(restaurant_id: str) -> Dict[str, Any]:
    for restaurant in MOCK_RESTAURANTS:
        if restaurant["restaurant_id"] == restaurant_id:
            return {
                **restaurant,
                "address": f"{restaurant['city']} Central Business District",
                "contact": "+91-98765-43210",
                "booking_notes": "Please arrive within 15 minutes of the slot.",
            }
    raise ValueError(f"Restaurant with id '{restaurant_id}' not found.")

