# cron-expression-parser

A cron expression parser with next-run-time calculation, built from
scratch: standard 5-field syntax (minute, hour, day-of-month, month,
day-of-week) with `*`, lists, ranges, and steps, plus correct
handling of cron's classic day-of-month/day-of-week quirk.

## Decisions worth knowing

- **When both day-of-month and day-of-week are restricted (neither
  is `*`), a day matches if EITHER condition is satisfied - logical
  OR, not AND.** This is a well-known cron oddity that trips people
  up constantly: `"0 0 1 * 1"` means "midnight on the 1st of the
  month, OR every Monday," not "midnight on whichever Monday happens
  to also be the 1st." Whether each field was literally written as
  `*` is recorded at parse time specifically so this rule can be
  applied correctly - a field's resolved value *set* alone can't
  reliably tell "wildcard" apart from "an explicit range that happens
  to cover everything."
- **Python's `datetime.weekday()` (Monday=0) is converted to cron's
  day-of-week convention (Sunday=0)** - `(dt.weekday() + 1) % 7` -
  rather than passed through unchanged, which would silently shift
  every day-of-week match by one day.
- **`next_run_after` is strictly after the given time**, even if that
  exact time already matches the schedule - this is what makes
  repeated calls actually advance through a sequence of runs instead
  of getting stuck returning the same timestamp forever.
- **The minute-by-minute search is bounded** (about 5 years' worth of
  minutes) so a schedule that can never actually occur (e.g. day 30
  of February) raises a clear error instead of looping forever.

## Usage

```python
from cron_expression_parser import CronSchedule
from datetime import datetime

backup = CronSchedule("30 2 * * 1-5")   # 2:30 AM on weekdays
backup.next_run_after(datetime(2026, 1, 1, 0, 0))   # 2026-01-01 02:30:00 (if a weekday)
```

## Tests

`pytest` (24 tests) plus an end-to-end demo: a weekday-only backup
job's next 7 runs confirmed to all land on weekdays and strictly
increase in time, and a monthly-report schedule combining "1st of
the month" with "every Monday" via the OR rule, confirmed to include
a Monday that is NOT the 1st (demonstrating OR rather than AND).

- `test_both_restricted_fields_use_or_not_and` is the direct
  regression coverage for the central day-of-month/day-of-week
  decision.
- `test_weekday_sunday_is_zero_matching_cron_convention` is the
  direct regression coverage for the weekday-convention conversion.
- `test_result_is_strictly_after_the_given_time_even_if_it_already_matches`
  covers the strictly-after decision.

## Known limitations

- Standard 5-field syntax only - no seconds field, no `@yearly`/
  `@daily`-style special strings, and no `L`/`W`/`#` extensions some
  cron implementations support (last day of month, nearest weekday,
  Nth weekday of month).
- `next_run_after` searches minute by minute rather than computing
  the next match analytically - fine for the schedules this is
  meant for, but not efficient for a search window spanning many
  years at once.
- No timezone awareness - all datetimes are treated as naive, in
  whatever timezone the caller's `datetime` objects already are.
