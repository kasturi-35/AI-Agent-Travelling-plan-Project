"""Flask application for the Intelligent Multi-Agent Travel Planner.

The planner uses transparent, illustrative sample data and deterministic agent
simulations. It does not query live transport fares, hotel availability, or prices.
"""

from datetime import date
from math import ceil

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

TRAVEL_TYPES = {"Adventure", "Relaxation", "Family", "Friends", "Solo"}
ACCOMMODATIONS = {"Budget", "Mid-range", "Luxury"}
TRANSPORT = {"Flight", "Train", "Bus", "Car"}

DESTINATIONS = [
    {
        "name": "Jaipur",
        "region": "Rajasthan",
        "types": ["Family", "Friends", "Solo", "Relaxation"],
        "description": "A colorful heritage city known for grand forts, lively bazaars, and Rajasthani food.",
        "attractions": ["Amber Fort", "City Palace", "Hawa Mahal", "Jantar Mantar"],
        "distance": 1.0,
    },
    {
        "name": "Goa",
        "region": "Goa",
        "types": ["Relaxation", "Friends", "Family", "Adventure"],
        "description": "A laid-back coastal escape with beaches, Portuguese-era heritage, and water activities.",
        "attractions": ["Old Goa", "Fontainhas", "Miramar Beach", "Local beach and water activities"],
        "distance": 1.4,
    },
    {
        "name": "Manali",
        "region": "Himachal Pradesh",
        "types": ["Adventure", "Family", "Friends", "Relaxation"],
        "description": "A Himalayan mountain town suited to scenic walks, mountain views, and outdoor adventures.",
        "attractions": ["Hadimba Temple", "Old Manali", "Solang Valley", "Manu Temple"],
        "distance": 1.6,
    },
    {
        "name": "Munnar",
        "region": "Kerala",
        "types": ["Relaxation", "Family", "Adventure", "Solo"],
        "description": "A quiet hill-station retreat surrounded by tea country and Western Ghats scenery.",
        "attractions": ["Tea Museum", "Mattupetty Dam", "Eravikulam area", "Tea garden viewpoints"],
        "distance": 1.5,
    },
    {
        "name": "Rishikesh",
        "region": "Uttarakhand",
        "types": ["Adventure", "Solo", "Friends", "Relaxation"],
        "description": "A riverside town blending yoga and ashram culture with outdoor activities in the foothills.",
        "attractions": ["Triveni Ghat", "Ram Jhula", "Beatles Ashram", "Riverside walks"],
        "distance": 1.2,
    },
    {
        "name": "Udaipur",
        "region": "Rajasthan",
        "types": ["Relaxation", "Family", "Friends", "Solo"],
        "description": "A lakeside heritage city with palace architecture, old-town lanes, and sunset views.",
        "attractions": ["City Palace", "Lake Pichola", "Saheliyon-ki-Bari", "Bagore Ki Haveli"],
        "distance": 1.1,
    },
]

HOTEL_RATES = {"Budget": 1800, "Mid-range": 4200, "Luxury": 9500}
FOOD_RATES = {"Budget": 650, "Mid-range": 1200, "Luxury": 2200}
SIGHTSEEING_RATES = {"Budget": 450, "Mid-range": 900, "Luxury": 1600}
HOTEL_NAMES = {
    "Budget": ["City Nest Guesthouse", "The Traveller's Stop"],
    "Mid-range": ["The Heritage House", "Maple Courtyard Hotel"],
    "Luxury": ["The Grand Retreat", "Palace View Resort"],
}


def _money(amount):
    return int(round(amount))


def _find_destination(name):
    return next((place for place in DESTINATIONS if place["name"].casefold() == name.casefold()), None)


def _transport_cost(mode, distance_factor, travelers):
    per_traveler = {
        "Flight": 4200,
        "Train": 1600,
        "Bus": 1000,
        "Car": 2400,
    }[mode]
    return _money(per_traveler * distance_factor * travelers)


def _build_itinerary(destination, days, travel_type):
    attractions = destination["attractions"]
    itinerary = []
    for day_number in range(days):
        first = attractions[(day_number * 2) % len(attractions)]
        second = attractions[(day_number * 2 + 1) % len(attractions)]
        if travel_type == "Adventure":
            evening = "Choose a nearby outdoor activity or take a relaxed recovery break"
        elif travel_type == "Relaxation":
            evening = "Unwind at a local café or enjoy a slow evening"
        elif travel_type == "Family":
            evening = "Enjoy an easy dinner and family-friendly local activity"
        else:
            evening = "Explore a nearby neighborhood at your own pace"
        itinerary.append(
            {
                "day": day_number + 1,
                "morning": f"Start leisurely; visit {first}",
                "afternoon": f"Explore {second}; allow time for local travel and a meal",
                "evening": evening,
            }
        )
    return itinerary


def create_plan(data):
    """Run the destination, budget, hotel, itinerary, and coordinator agents."""
    errors = {}
    origin = str(data.get("origin", "")).strip()
    preferred = str(data.get("destination", "")).strip()
    travel_type = data.get("travel_type")
    accommodation = data.get("accommodation")
    transport = data.get("transport")

    if not origin or len(origin) > 80:
        errors["origin"] = "Enter a starting location (up to 80 characters)."
    if len(preferred) > 80:
        errors["destination"] = "Destination must be 80 characters or fewer."
    if travel_type not in TRAVEL_TYPES:
        errors["travel_type"] = "Choose a valid travel type."
    if accommodation not in ACCOMMODATIONS:
        errors["accommodation"] = "Choose a valid accommodation preference."
    if transport not in TRANSPORT:
        errors["transport"] = "Choose a valid transportation preference."

    try:
        start = date.fromisoformat(data.get("start_date", ""))
        end = date.fromisoformat(data.get("end_date", ""))
        nights = (end - start).days
        if nights < 1:
            errors["end_date"] = "The end date must be after the start date."
        elif nights > 30:
            errors["end_date"] = "Trips can be up to 30 nights."
    except (TypeError, ValueError):
        start = end = None
        nights = 0
        errors["start_date"] = "Enter valid travel start and end dates."

    try:
        budget = float(data.get("budget", ""))
        if not 1000 <= budget <= 100000000:
            errors["budget"] = "Budget must be between ₹1,000 and ₹10,00,00,000."
    except (TypeError, ValueError):
        budget = 0
        errors["budget"] = "Enter a valid total budget in rupees."

    try:
        travelers = int(data.get("travelers", ""))
        if not 1 <= travelers <= 20:
            errors["travelers"] = "Travelers must be between 1 and 20."
    except (TypeError, ValueError):
        travelers = 0
        errors["travelers"] = "Enter a valid number of travelers."

    if errors:
        return None, errors

    matching = _find_destination(preferred) if preferred else None
    if preferred:
        destination = matching or {
            "name": preferred,
            "region": "",
            "types": [travel_type],
            "description": (
                "Your preferred destination. Attraction-specific sample data is not available, "
                "so the itinerary uses flexible local-exploration suggestions."
            ),
            "attractions": ["Explore a locally recommended landmark", "Discover a nearby neighborhood"],
            "distance": 1.25,
        }
        suggestions = [place for place in DESTINATIONS if place["name"] != destination["name"]][:3]
    else:
        ranked = sorted(
            DESTINATIONS,
            key=lambda place: (travel_type in place["types"], place["name"]),
            reverse=True,
        )
        destination = ranked[0]
        suggestions = ranked[1:4]

    distance_factor = destination.get("distance", 1.25)
    rooms = ceil(travelers / 2)
    transport_cost = _transport_cost(transport, distance_factor, travelers)
    hotel_cost = _money(HOTEL_RATES[accommodation] * rooms * nights)
    food_cost = _money(FOOD_RATES[accommodation] * travelers * (nights + 1))
    sightseeing_cost = _money(SIGHTSEEING_RATES[accommodation] * travelers * nights)
    total = transport_cost + hotel_cost + food_cost + sightseeing_cost
    remaining = _money(budget - total)

    hotel_recommendations = []
    for tier, rate in HOTEL_RATES.items():
        hotel_recommendations.append(
            {
                "tier": tier,
                "name": HOTEL_NAMES[tier][0 if travelers <= 2 else 1],
                "price_per_room_per_night": rate,
                "estimated_total": _money(rate * rooms * nights),
                "rating": {"Budget": "4.1", "Mid-range": "4.4", "Luxury": "4.7"}[tier],
                "selected": tier == accommodation,
            }
        )

    tips = [
        "Costs are illustrative planning estimates, not live quotes or guaranteed prices.",
        f"Budget for {rooms} room(s) based on an estimate of up to two travelers per room; confirm occupancy directly.",
        "Check transport schedules, entry fees, local weather, and cancellation terms before booking.",
    ]
    if remaining < 0:
        tips.insert(0, f"This estimate is ₹{abs(remaining):,} over budget. Consider a lower-cost stay or transport option.")
    else:
        tips.insert(0, f"Estimated budget buffer: ₹{remaining:,}. Keep a contingency for price changes.")

    return {
        "destination": {
            "name": destination["name"],
            "region": destination.get("region", ""),
            "description": destination["description"],
            "attractions": destination["attractions"],
        },
        "suggestions": [
            {"name": place["name"], "description": place["description"]}
            for place in suggestions
        ],
        "travelers": travelers,
        "nights": nights,
        "dates": {"start": start.isoformat(), "end": end.isoformat()},
        "budget": _money(budget),
        "costs": {
            "transportation": transport_cost,
            "accommodation": hotel_cost,
            "food": food_cost,
            "sightseeing": sightseeing_cost,
            "total": total,
            "remaining": remaining,
        },
        "within_budget": total <= budget,
        "hotels": hotel_recommendations,
        "itinerary": _build_itinerary(destination, nights + 1, travel_type),
        "tips": tips,
        "agents": [
            {
                "name": "Destination Agent",
                "status": "complete",
                "detail": "Chooses a destination and attractions to match your travel style.",
            },
            {
                "name": "Budget Agent",
                "status": "complete",
                "detail": "Estimates transport, stay, food, and sightseeing costs against your budget.",
            },
            {
                "name": "Hotel Agent",
                "status": "complete",
                "detail": "Compares sample budget, mid-range, and luxury stay options.",
            },
            {
                "name": "Itinerary Agent",
                "status": "complete",
                "detail": "Arranges sightseeing into a relaxed morning-to-evening daily plan.",
            },
            {
                "name": "Coordinator",
                "status": "complete",
                "detail": "Combines agent recommendations, costs, and tips into your final plan.",
            },
        ],
        "notice": "Sample estimates only — no live prices, bookings, or availability are checked.",
    }, None


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/plan")
def plan_trip():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Please submit travel details as a JSON object."}), 400
    result, errors = create_plan(data)
    if errors:
        return jsonify({"errors": errors}), 400
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
