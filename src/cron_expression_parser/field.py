"""Parses one field of a standard 5-field cron expression
(minute/hour/day-of-month/month/day-of-week) into the concrete set
of values it matches: `*`, a single number, a comma-separated list,
an inclusive range `a-b`, and a step `a-b/n` or `*/n`."""

from __future__ import annotations

__all__ = ["CronSyntaxError", "parse_field"]


class CronSyntaxError(ValueError):
    pass


def parse_field(field: str, minimum: int, maximum: int) -> set[int]:
    values: set[int] = set()
    for part in field.split(","):
        values |= _parse_part(part, minimum, maximum)

    for value in values:
        if not minimum <= value <= maximum:
            raise CronSyntaxError(
                f"value {value} out of range {minimum}-{maximum} in field {field!r}"
            )

    return values


def _parse_part(part: str, minimum: int, maximum: int) -> set[int]:
    base, _, step_str = part.partition("/")
    step = 1
    if step_str:
        if not step_str.isdigit() or int(step_str) <= 0:
            raise CronSyntaxError(f"invalid step value in {part!r}")
        step = int(step_str)

    if base == "*":
        start, end = minimum, maximum
    elif "-" in base:
        start_str, _, end_str = base.partition("-")
        if not (start_str.lstrip("-").isdigit() and end_str.isdigit()):
            raise CronSyntaxError(f"invalid range in {part!r}")
        start, end = int(start_str), int(end_str)
        if start > end:
            raise CronSyntaxError(f"range start exceeds end in {part!r}")
    elif base.isdigit():
        start = end = int(base)
    else:
        raise CronSyntaxError(f"could not parse field part: {part!r}")

    return set(range(start, end + 1, step))
