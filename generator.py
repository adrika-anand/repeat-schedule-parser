
from datetime import datetime, date, timedelta
import calendar


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DEFAULT_TIME = "09:00"

# Search up to 500 years for long-running annual schedules
MAX_SEARCH_DAYS = 366 * 500


# --------------------------------------------------
# 1. VALIDATE AND NORMALIZE DATE
# --------------------------------------------------

def parse_end_date(value):

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValueError("Invalid end date. Use YYYY-MM-DD format.")

    raise ValueError("Invalid end date.")


# --------------------------------------------------
# 2. FIND MONTHLY ORDINAL WEEKDAY
# --------------------------------------------------

def get_monthly_weekday(year, month, weekday, occurrence):

    # Last occurrence of a weekday
    if occurrence == -1:

        last_day_number = calendar.monthrange(year, month)[1]

        last_day = date(year, month, last_day_number)

        target_day = last_day - timedelta(
            days=(last_day.weekday() - weekday) % 7
        )

        return target_day

    # First, second, third or fourth occurrence
    first_day = date(year, month, 1)

    first_match = first_day + timedelta(
        days=(weekday - first_day.weekday()) % 7
    )

    target_day = first_match + timedelta(
        weeks=occurrence - 1
    )

    # Check that the occurrence belongs to this month
    if target_day.month != month:
        return None

    return target_day


# --------------------------------------------------
# 3. MAIN GENERATOR FUNCTION
# --------------------------------------------------

def generate_dates(rule, now, n):

    """
    Generate upcoming schedule occurrences.

    Parameters:
        rule : Dictionary returned by parser.py
        now  : Current datetime
        n    : Number of upcoming occurrences

    Returns:
        A tuple containing:
        (list of datetime objects, message)
    """

    # --------------------------------------------------
    # STEP 1: VALIDATE INPUTS
    # --------------------------------------------------

    if not isinstance(rule, dict):
        raise ValueError("Invalid schedule rule.")

    if not isinstance(now, datetime):
        raise ValueError("now must be a datetime object.")

    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        raise ValueError("Number of occurrences must be positive.")

    # --------------------------------------------------
    # STEP 2: READ WEEKLY SCHEDULE
    # --------------------------------------------------

    days = rule.get("days") or []

    if not isinstance(days, list):
        raise ValueError("Days must be provided as a list.")

    if any(
        not isinstance(day, int)
        or isinstance(day, bool)
        or day not in range(7)
        for day in days
    ):
        raise ValueError("Weekdays must be between 0 and 6.")

    days = sorted(set(days))

    # --------------------------------------------------
    # STEP 3: READ MONTHLY DATE
    # --------------------------------------------------

    month_days = rule.get("day_of_month")

    if isinstance(month_days, int):
        month_days = [month_days]

    month_days = month_days or []

    if not isinstance(month_days, list):
        raise ValueError("Monthly dates must be a list.")

    if any(
        not isinstance(day, int)
        or isinstance(day, bool)
        or not 1 <= day <= 31
        for day in month_days
    ):
        raise ValueError("Monthly dates must be between 1 and 31.")

    month_days = sorted(set(month_days))

    # --------------------------------------------------
    # STEP 4: READ MONTHLY WEEKDAY
    # --------------------------------------------------

    monthly_weekday = rule.get("monthly_weekday")

    if monthly_weekday is not None:

        if not isinstance(monthly_weekday, dict):
            raise ValueError("Invalid monthly weekday rule.")

        weekday = monthly_weekday.get("weekday")
        occurrence = monthly_weekday.get("occurrence")

        if (
            not isinstance(weekday, int)
            or isinstance(weekday, bool)
            or weekday not in range(7)
        ):
            raise ValueError("Invalid monthly weekday.")

        if occurrence not in (1, 2, 3, 4, -1):
            raise ValueError(
                "Monthly occurrence must be 1, 2, 3, 4 or -1."
            )

    # --------------------------------------------------
    # STEP 5: READ YEARLY DATE
    # --------------------------------------------------

    yearly_date = rule.get("yearly_date")

    if yearly_date is not None:

        if not isinstance(yearly_date, dict):
            raise ValueError("Invalid yearly date rule.")

        month = yearly_date.get("month")
        day = yearly_date.get("day")

        if (
            not isinstance(month, int)
            or isinstance(month, bool)
            or not 1 <= month <= 12
        ):
            raise ValueError("Invalid yearly month.")

        if (
            not isinstance(day, int)
            or isinstance(day, bool)
            or not 1 <= day <= 31
        ):
            raise ValueError("Invalid yearly day.")

        # Validate the date using a leap year.
        # This allows 29 February.
        try:
            date(2024, month, day)
        except ValueError:
            raise ValueError("Invalid yearly date.")

    # --------------------------------------------------
    # STEP 6: CHECK THAT A SCHEDULE EXISTS
    # --------------------------------------------------

    if not any([
        days,
        month_days,
        monthly_weekday,
        yearly_date
    ]):
        raise ValueError("No valid recurrence pattern found.")

    # --------------------------------------------------
    # STEP 7: READ SCHEDULED TIME
    # --------------------------------------------------

    time_string = rule.get("time") or DEFAULT_TIME

    try:
        scheduled_time = datetime.strptime(
            time_string,
            "%H:%M"
        ).time()

    except (ValueError, TypeError):
        raise ValueError("Invalid time. Use HH:MM format.")

    # --------------------------------------------------
    # STEP 8: READ END DATE
    # --------------------------------------------------

    end_date = parse_end_date(rule.get("end"))

    today = now.date()

    if end_date is not None and end_date < today:
        raise ValueError("End date is before the current date.")

    # --------------------------------------------------
    # STEP 9: READ WEEKLY INTERVAL
    # --------------------------------------------------

    interval = rule.get("interval_weeks", 1)

    if (
        not isinstance(interval, int)
        or isinstance(interval, bool)
        or interval <= 0
    ):
        raise ValueError("Weekly interval must be positive.")

    # --------------------------------------------------
    # STEP 10: READ MAXIMUM OCCURRENCE COUNT
    # --------------------------------------------------

    max_count = rule.get("max_count")

    if max_count is not None:

        if (
            not isinstance(max_count, int)
            or isinstance(max_count, bool)
            or max_count <= 0
        ):
            raise ValueError(
                "Maximum occurrence count must be positive."
            )

    # The frontend's requested count and parser's maximum
    # occurrence count must both be respected.
    target_count = n

    if max_count is not None:
        target_count = min(n, max_count)

    # --------------------------------------------------
    # STEP 11: ESTABLISH WEEKLY ANCHOR
    # --------------------------------------------------

    # Monday of the current week is the common anchor.
    # This keeps multiple weekdays aligned in alternate weeks.

    week_start = today - timedelta(days=today.weekday())

    # --------------------------------------------------
    # STEP 12: GENERATE UPCOMING OCCURRENCES
    # --------------------------------------------------

    results = []

    current_date = today

    for _ in range(MAX_SEARCH_DAYS):

        # Stop after the specified end date
        if end_date is not None and current_date > end_date:
            break

        matches = False

        # --------------------------------------------------
        # A. WEEKLY RECURRENCE
        # --------------------------------------------------

        if current_date.weekday() in days:

            weeks_passed = (
                current_date - week_start
            ).days // 7

            if weeks_passed % interval == 0:
                matches = True

        # --------------------------------------------------
        # B. MONTHLY DATE RECURRENCE
        # --------------------------------------------------

        # Example: Every month on the 31st
        # Months without a 31st are automatically skipped.

        if current_date.day in month_days:
            matches = True

        # --------------------------------------------------
        # C. MONTHLY ORDINAL WEEKDAY RECURRENCE
        # --------------------------------------------------

        # Example: Last Friday of every month

        if monthly_weekday:

            target_day = get_monthly_weekday(
                current_date.year,
                current_date.month,
                monthly_weekday["weekday"],
                monthly_weekday["occurrence"]
            )

            if target_day == current_date:
                matches = True

        # --------------------------------------------------
        # D. YEARLY RECURRENCE
        # --------------------------------------------------

        # Example: Every year on 29 February
        # Non-leap years are automatically skipped.

        if yearly_date:

            if (
                current_date.month == yearly_date["month"]
                and current_date.day == yearly_date["day"]
            ):
                matches = True

        # --------------------------------------------------
        # STEP 13: ADD MATCHING DATE AND TIME
        # --------------------------------------------------

        if matches:

            occurrence = datetime.combine(
                current_date,
                scheduled_time
            )

            # Ignore past occurrences
            if occurrence >= now:

                # Check end date
                if (
                    end_date is None
                    or occurrence.date() <= end_date
                ):

                    results.append(occurrence)

                    # Stop when requested count is reached
                    if len(results) >= target_count:
                        break

        # Move to next calendar day
        current_date += timedelta(days=1)

    # --------------------------------------------------
    # STEP 14: RETURN RESULTS
    # --------------------------------------------------

    if not results:
        return [], "No upcoming occurrences found."

    return results, "Schedule generated successfully."
