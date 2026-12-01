
from datetime import datetime
from generator import generate_dates


# Test 1: Every Monday and Thursday at 6 PM

rule = {
    "days": [0, 3],
    "day_of_month": None,
    "time": "18:00",
    "end": None,
    "interval_weeks": 1,
    "max_count": None,
    "warnings": []
}

now = datetime(2026, 12, 1, 10, 0)

dates, message = generate_dates(rule, now, 5)

print("\nTEST 1: Weekly Schedule")

for d in dates:
    print(d.strftime("%A, %d %B %Y - %I:%M %p"))

print(message)


# Test 2: Every other Friday

rule2 = {
    "days": [4],
    "day_of_month": None,
    "time": "19:30",
    "end": None,
    "interval_weeks": 2,
    "max_count": None,
    "warnings": []
}

dates, message = generate_dates(rule2, now, 5)

print("\nTEST 2: Every Other Friday")

for d in dates:
    print(d.strftime("%A, %d %B %Y - %I:%M %p"))

print(message)


# Test 3: 31st of every month

rule3 = {
    "days": [],
    "day_of_month": 31,
    "time": "10:00",
    "end": None,
    "interval_weeks": 1,
    "max_count": None,
    "warnings": []
}

dates, message = generate_dates(rule3, now, 5)

print("\nTEST 3: Monthly Schedule")

for d in dates:
    print(d.strftime("%d %B %Y - %I:%M %p"))

print(message)
