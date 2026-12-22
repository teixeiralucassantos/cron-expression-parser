from datetime import datetime

import pytest

from cron_expression_parser import CronSchedule, CronSyntaxError


class TestParsing:
    def test_wrong_field_count_raises(self):
        with pytest.raises(CronSyntaxError, match="5 fields"):
            CronSchedule("* * * *")


class TestMatches:
    def test_every_minute(self):
        s = CronSchedule("* * * * *")
        assert s.matches(datetime(2026, 1, 1, 12, 0))
        assert s.matches(datetime(2026, 1, 1, 23, 59))

    def test_specific_time_of_day(self):
        s = CronSchedule("30 9 * * *")
        assert s.matches(datetime(2026, 1, 1, 9, 30))
        assert not s.matches(datetime(2026, 1, 1, 9, 31))
        assert not s.matches(datetime(2026, 1, 1, 10, 30))

    def test_weekday_sunday_is_zero_matching_cron_convention(self):
        """Python's datetime.weekday() has Monday=0; cron has
        Sunday=0 - the conversion must actually happen, not just
        pass Python's convention through unchanged."""
        s = CronSchedule("0 0 * * 0")
        # 2026-01-04 is a Sunday.
        assert s.matches(datetime(2026, 1, 4, 0, 0))
        # 2026-01-05 is a Monday.
        assert not s.matches(datetime(2026, 1, 5, 0, 0))


class TestDayOfMonthDayOfWeekOrRule:
    def test_both_restricted_fields_use_or_not_and(self):
        """The classic cron quirk: '0 0 1 * 1' means midnight on the
        1st of the month OR every Monday - not AND, which would
        require the 1st to also happen to be a Monday."""
        s = CronSchedule("0 0 1 * 1")
        # 2026-01-01 is a Thursday - matches via day-of-month.
        assert s.matches(datetime(2026, 1, 1, 0, 0))
        # 2026-01-05 is a Monday, not the 1st - matches via day-of-week.
        assert s.matches(datetime(2026, 1, 5, 0, 0))
        # 2026-01-06 is a Tuesday, not the 1st - matches neither.
        assert not s.matches(datetime(2026, 1, 6, 0, 0))

    def test_only_day_of_month_restricted_ignores_day_of_week_entirely(self):
        s = CronSchedule("0 0 15 * *")
        assert s.matches(datetime(2026, 1, 15, 0, 0))
        assert not s.matches(datetime(2026, 1, 16, 0, 0))

    def test_only_day_of_week_restricted_ignores_day_of_month_entirely(self):
        s = CronSchedule("0 0 * * 1")
        # 2026-01-05 is a Monday.
        assert s.matches(datetime(2026, 1, 5, 0, 0))
        assert not s.matches(datetime(2026, 1, 6, 0, 0))

    def test_neither_restricted_matches_every_day(self):
        s = CronSchedule("0 0 * * *")
        assert s.matches(datetime(2026, 1, 1, 0, 0))
        assert s.matches(datetime(2026, 6, 15, 0, 0))


class TestNextRunAfter:
    def test_finds_the_next_matching_minute_later_the_same_day(self):
        s = CronSchedule("30 9 * * *")
        result = s.next_run_after(datetime(2026, 1, 1, 8, 0))
        assert result == datetime(2026, 1, 1, 9, 30)

    def test_result_is_strictly_after_the_given_time_even_if_it_already_matches(self):
        """Being AT a matching minute does not count - the next run
        must be strictly later, which is what makes repeated calls
        advance instead of getting stuck returning the same time."""
        s = CronSchedule("30 9 * * *")
        result = s.next_run_after(datetime(2026, 1, 1, 9, 30))
        assert result == datetime(2026, 1, 2, 9, 30)

    def test_every_15_minutes(self):
        s = CronSchedule("*/15 * * * *")
        assert s.next_run_after(datetime(2026, 1, 1, 0, 7)) == datetime(2026, 1, 1, 0, 15)

    def test_rolls_over_into_the_next_month(self):
        s = CronSchedule("0 0 1 * *")
        result = s.next_run_after(datetime(2026, 1, 15, 0, 0))
        assert result == datetime(2026, 2, 1, 0, 0)

    def test_result_satisfies_the_schedule(self):
        s = CronSchedule("0 0 1 * 1")
        result = s.next_run_after(datetime(2026, 1, 2, 0, 0))
        assert s.matches(result)
