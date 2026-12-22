"""A parsed cron schedule (5 fields: minute, hour, day-of-month,
month, day-of-week), with next-run-time calculation that correctly
implements cron's day-of-month/day-of-week OR rule."""

from __future__ import annotations

from datetime import datetime, timedelta

from .field import CronSyntaxError, parse_field

__all__ = ["CronSchedule"]

_MAX_SEARCH_MINUTES = 5 * 366 * 24 * 60  # about 5 years, a generous but finite bound


class CronSchedule:
    def __init__(self, expression: str) -> None:
        parts = expression.split()
        if len(parts) != 5:
            raise CronSyntaxError(
                f"expected 5 fields (minute hour day month weekday), got {len(parts)}: {expression!r}"
            )

        minute_field, hour_field, dom_field, month_field, dow_field = parts
        self.minutes = parse_field(minute_field, 0, 59)
        self.hours = parse_field(hour_field, 0, 23)
        self.days_of_month = parse_field(dom_field, 1, 31)
        self.months = parse_field(month_field, 1, 12)
        self.days_of_week = parse_field(dow_field, 0, 6)  # 0 = Sunday, matching cron convention

        # Whether each of dom/dow was left as "*" matters for the OR
        # rule below, so it's recorded at parse time rather than
        # inferred later from the field's value set (which couldn't
        # reliably distinguish "*" from an explicit full range).
        self._dom_is_wildcard = dom_field == "*"
        self._dow_is_wildcard = dow_field == "*"

    def _day_matches(self, dt: datetime) -> bool:
        # The classic cron quirk: when BOTH day-of-month and
        # day-of-week are restricted (neither is "*"), a day matches
        # if EITHER condition is satisfied (logical OR), not both
        # (AND) as every other field combination works. When only
        # one of the two is restricted, only that one needs to match.
        dom_match = dt.day in self.days_of_month
        # Python's weekday(): Monday=0..Sunday=6; cron's day-of-week:
        # Sunday=0..Saturday=6 - converting is necessary, not optional.
        cron_weekday = (dt.weekday() + 1) % 7
        dow_match = cron_weekday in self.days_of_week

        if self._dom_is_wildcard and self._dow_is_wildcard:
            return True
        if self._dom_is_wildcard:
            return dow_match
        if self._dow_is_wildcard:
            return dom_match
        return dom_match or dow_match

    def matches(self, dt: datetime) -> bool:
        return (
            dt.minute in self.minutes
            and dt.hour in self.hours
            and dt.month in self.months
            and self._day_matches(dt)
        )

    def next_run_after(self, after: datetime) -> datetime:
        """The earliest minute-aligned datetime strictly after
        `after` that matches this schedule. Searches minute by
        minute, bounded so a never-satisfiable expression (e.g.
        February 30th) fails loudly instead of hanging forever."""
        candidate = (after + timedelta(minutes=1)).replace(second=0, microsecond=0)

        for _ in range(_MAX_SEARCH_MINUTES):
            if self.matches(candidate):
                return candidate
            candidate += timedelta(minutes=1)

        raise CronSyntaxError(
            "no matching run time found within the search window - "
            "the expression may be impossible to satisfy (e.g. February 30th)"
        )
