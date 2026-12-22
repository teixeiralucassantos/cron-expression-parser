import pytest

from cron_expression_parser import CronSyntaxError, parse_field


class TestWildcard:
    def test_asterisk_covers_the_full_range(self):
        assert parse_field("*", 0, 5) == {0, 1, 2, 3, 4, 5}


class TestSingleValue:
    def test_single_number(self):
        assert parse_field("5", 0, 59) == {5}

    def test_out_of_range_raises(self):
        with pytest.raises(CronSyntaxError):
            parse_field("99", 0, 59)


class TestList:
    def test_comma_separated_values(self):
        assert parse_field("1,3,5", 0, 59) == {1, 3, 5}


class TestRange:
    def test_inclusive_range(self):
        assert parse_field("10-12", 0, 59) == {10, 11, 12}

    def test_reversed_range_raises(self):
        with pytest.raises(CronSyntaxError):
            parse_field("12-10", 0, 59)


class TestStep:
    def test_step_on_wildcard(self):
        assert parse_field("*/15", 0, 59) == {0, 15, 30, 45}

    def test_step_on_a_range(self):
        assert parse_field("0-10/2", 0, 59) == {0, 2, 4, 6, 8, 10}

    def test_zero_step_raises(self):
        with pytest.raises(CronSyntaxError):
            parse_field("*/0", 0, 59)


class TestCombinedParts:
    def test_list_combining_a_range_and_a_step(self):
        assert parse_field("1,5,10-12", 0, 59) == {1, 5, 10, 11, 12}


class TestMalformed:
    def test_garbage_raises(self):
        with pytest.raises(CronSyntaxError):
            parse_field("abc", 0, 59)
