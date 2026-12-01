



import re
from datetime import date, datetime, timedelta


# --------------------------------------------------
# 1. NORMALIZE INPUT
# --------------------------------------------------

def normalize(text):

    text = text.lower().strip()
    text = text.replace("p.m.", "pm").replace("a.m.", "am")

    # Weekday abbreviations
    aliases = {
        r"\bmon(?:day|days)?\b": "monday",
        r"\btues?(?:day|days)?\b": "tuesday",
        r"\bwed(?:nesday|nesdays)?\b": "wednesday",
        r"\bthu(?:rsday|rsdays)?\b": "thursday",
        r"\bfri(?:day|days)?\b": "friday",
        r"\bsat(?:urday|urdays)?\b": "saturday",
        r"\bsun(?:day|days)?\b": "sunday"
    }

    for pattern, replacement in aliases.items():
        text = re.sub(pattern, replacement, text)

    # Expand weekdays and weekends
    text = re.sub(
        r"\bweekdays?\b",
        "monday tuesday wednesday thursday friday",
        text
    )

    text = re.sub(
        r"\bweekends?\b",
        "saturday sunday",
        text
    )

    # Daily expressions
    text = re.sub(
        r"\b(daily|everyday|each day)\b",
        "every day",
        text
    )

    # Fortnightly expressions
    text = re.sub(
        r"\b(fortnightly|biweekly)\b",
        "every 2 weeks",
        text
    )

    # Number words used for durations and intervals
    number_words = {
        "one": "1", "two": "2", "three": "3",
        "four": "4", "five": "5", "six": "6",
        "seven": "7", "eight": "8", "nine": "9",
        "ten": "10", "eleven": "11", "twelve": "12"
    }

    for word, number in number_words.items():
        text = re.sub(
            rf"\b{word}\b(?=\s+(?:days?|weeks?|times|occurrences))",
            number,
            text
        )

    return text


# --------------------------------------------------
# 2. EXTRACT WEEKDAYS
# --------------------------------------------------

DAY_NAMES = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6
}


def extract_days(text):

    if re.search(r"\bevery day\b", text):
        return list(range(7))

    days = []

    for day, number in DAY_NAMES.items():
        if re.search(rf"\b{day}\b", text):
            days.append(number)

    return sorted(set(days))


# --------------------------------------------------
# 3. EXTRACT MONTHLY DATE
# --------------------------------------------------

def extract_day_of_month(text):

    monthly = re.search(
        r"\b(?:every|each)\s+month\b|\bmonthly\b|\bof\s+the\s+month\b",
        text
    )

    if not monthly:
        return None

    matches = re.findall(
        r"\b(\d{1,2})(?:st|nd|rd|th)\b",
        text
    )

    if not matches:
        return None

    days = sorted(set(int(value) for value in matches))

    if any(day < 1 or day > 31 for day in days):
        raise ValueError("Monthly dates must be between 1 and 31.")

    return days


# --------------------------------------------------
# 4. EXTRACT MONTHLY ORDINAL WEEKDAY
# --------------------------------------------------

def extract_monthly_weekday(text):

    pattern = (
        r"\b(first|second|third|fourth|last)\s+"
        r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
        r"\s+of\s+(?:the\s+)?month\b"
    )

    match = re.search(pattern, text)

    if not match:
        return None

    positions = {
        "first": 1,
        "second": 2,
        "third": 3,
        "fourth": 4,
        "last": -1
    }

    return {
        "weekday": DAY_NAMES[match.group(2)],
        "occurrence": positions[match.group(1)]
    }


# --------------------------------------------------
# 5. EXTRACT YEARLY DATE
# --------------------------------------------------

def extract_yearly_date(text):

    yearly = re.search(
        r"\b(?:every year|each year|annually|yearly)\b",
        text
    )

    if not yearly:
        return None

    months = {
        "january": 1, "february": 2, "march": 3,
        "april": 4, "may": 5, "june": 6,
        "july": 7, "august": 8, "september": 9,
        "october": 10, "november": 11, "december": 12
    }

    month_pattern = "|".join(months.keys())

    match = re.search(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+"
        rf"({month_pattern})\b",
        text
    )

    if not match:
        match = re.search(
            rf"\b({month_pattern})\s+"
            rf"(\d{{1,2}})(?:st|nd|rd|th)?\b",
            text
        )

        if not match:
            return None

        month = months[match.group(1)]
        day = int(match.group(2))

    else:
        day = int(match.group(1))
        month = months[match.group(2)]

    # Validate date, allowing 29 February
    try:
        date(2024, month, day)
    except ValueError:
        raise ValueError("Invalid yearly date.")

    return {
        "month": month,
        "day": day
    }


# --------------------------------------------------
# 6. EXTRACT TIME
# --------------------------------------------------

def extract_time(text):

    if re.search(r"\b(noon|midday)\b", text):
        return "12:00"

    if re.search(r"\bmidnight\b", text):
        return "00:00"

    # 12-hour time
    match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b",
        text
    )

    if match:

        hour = int(match.group(1))
        minute = int(match.group(2) or 0)

        if not 1 <= hour <= 12 or minute > 59:
            raise ValueError("Invalid time.")

        if match.group(3) == "pm" and hour != 12:
            hour += 12

        if match.group(3) == "am" and hour == 12:
            hour = 0

        return f"{hour:02d}:{minute:02d}"

    # Time followed by morning/afternoon/evening/night
    match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s*"
        r"(?:in\s+the\s+)?(morning|afternoon|evening|night)\b",
        text
    )

    if match:

        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        period = match.group(3)

        if not 1 <= hour <= 12 or minute > 59:
            raise ValueError("Invalid time.")

        if period == "morning":
            if hour == 12:
                hour = 0
        elif period in ("afternoon", "evening", "night"):
            if hour != 12:
                hour += 12

        return f"{hour:02d}:{minute:02d}"

    # 24-hour time
    match = re.search(
        r"\b([01]?\d|2[0-3]):([0-5]\d)\b",
        text
    )

    if match:
        return f"{int(match.group(1)):02d}:{int(match.group(2)):02d}"

    return None


# --------------------------------------------------
# 7. PARSE END DATE
# --------------------------------------------------

def parse_date_string(value, today):

    value = value.strip().rstrip("., ")

    formats = [
        "%Y-%m-%d",
        "%d %B %Y", "%d %b %Y",
        "%B %d %Y", "%b %d %Y",
        "%B %d, %Y", "%b %d, %Y",
        "%d %B", "%d %b",
        "%B %d", "%b %d"
    ]

    for fmt in formats:
        try:
            parsed = datetime.strptime(value, fmt).date()

            if "%Y" not in fmt:
                parsed = parsed.replace(year=today.year)

                if parsed < today:
                    parsed = parsed.replace(year=today.year + 1)

            return parsed

        except ValueError:
            continue

    raise ValueError("Could not understand the ending date.")


# --------------------------------------------------
# 8. EXTRACT END DATE / DURATION / COUNT
# --------------------------------------------------

def extract_end(text, today):

    match = re.search(
        r"\b(?:until|till|through|by|ending on|ends on)\s+"
        r"(.+?)(?=\s+(?:at|for)\b|$)",
        text
    )

    if match:
        return parse_date_string(match.group(1), today), None

    match = re.search(
        r"\bfor\s+(?:the\s+next\s+)?(\d+)\s+weeks?\b",
        text
    )

    if match:
        weeks = int(match.group(1))
        if weeks <= 0:
            raise ValueError("Duration must be positive.")
        return today + timedelta(weeks=weeks), None

    match = re.search(
        r"\bfor\s+(?:the\s+next\s+)?(\d+)\s+days?\b",
        text
    )

    if match:
        days = int(match.group(1))
        if days <= 0:
            raise ValueError("Duration must be positive.")
        return today + timedelta(days=days), None

    match = re.search(
        r"\bfor\s+(\d+)\s+(?:times|occurrences|repetitions)\b",
        text
    )

    if match:
        count = int(match.group(1))
        if count <= 0:
            raise ValueError("Occurrence count must be positive.")
        return None, count

    return None, None


# --------------------------------------------------
# 9. EXTRACT WEEKLY INTERVAL
# --------------------------------------------------

def extract_interval(text):

    if re.search(r"\bevery other\b", text):
        return 2

    match = re.search(
        r"\bevery\s+(\d+)\s+weeks?\b",
        text
    )

    if match:
        interval = int(match.group(1))

        if interval <= 0:
            raise ValueError("Weekly interval must be positive.")

        return interval

    return 1


# --------------------------------------------------
# 10. MAIN PARSER
# --------------------------------------------------

def parse_schedule(text, today):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Please enter a schedule.")

    if not isinstance(today, date):
        raise ValueError("Invalid reference date.")

    text = normalize(text)

    warnings = []

    # Extract recurrence patterns
    monthly_weekday = extract_monthly_weekday(text)
    yearly_date = extract_yearly_date(text)
    day_of_month = extract_day_of_month(text)

    days = extract_days(text)

    # Do not interpret monthly or yearly weekdays as weekly recurrence
    if monthly_weekday:
        days = []

    scheduled_time = extract_time(text)

    if scheduled_time is None:
        scheduled_time = "09:00"
        warnings.append(
            "No time specified. Default time of 09:00 AM assumed."
        )

    end, max_count = extract_end(text, today)
    interval_weeks = extract_interval(text)

    # Validate that a recurrence pattern exists
    if not any([days, day_of_month, monthly_weekday, yearly_date]):
        raise ValueError(
            "Could not identify a valid recurrence pattern."
        )

    if end and end < today:
        raise ValueError("End date is before the current date.")

    # Weekly interval applies only to weekly schedules
    if interval_weeks > 1 and not days:
        warnings.append(
            "Weekly interval was provided without a weekly weekday."
        )

    return {
        "days": days,
        "day_of_month": day_of_month,
        "monthly_weekday": monthly_weekday,
        "yearly_date": yearly_date,
        "time": scheduled_time,
        "end": end.isoformat() if end else None,
        "interval_weeks": interval_weeks,
        "max_count": max_count,
        "warnings": warnings
    }
