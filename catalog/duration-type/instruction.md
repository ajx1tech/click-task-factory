# Add a `DURATION` parameter type to Click

Click can convert text to `int`, `float`, `datetime` and `uuid.UUID`, but has nothing for
time spans such as `90s` or `1h30m`. Add a duration parameter type that converts text to a
`datetime.timedelta`.

## Requirements

1. `click.DURATION` is a ready-made instance of a new parameter type. Put the class in
   `click/types.py` (next to the other types, e.g. `DurationParamType`) and export `DURATION`
   from the `click` package like `click.UUID`.
2. The type's `name` is `"duration"` and `repr(click.DURATION)` is `"DURATION"`.
3. A duration is one or more components written back to back, each a non-negative integer or
   decimal number followed by a unit. Units: `w` weeks, `d` days, `h` hours, `m` minutes,
   `s` seconds, `ms` milliseconds. Components are added together; units may appear in any
   order and may repeat.
   - `"1h30m"` -> 1 hour 30 minutes, `"1.5h"` -> 1 hour 30 minutes, `"250ms"` -> 0.25 seconds,
     `"30s30s"` -> 1 minute.
4. Unit letters are case-insensitive and leading/trailing whitespace is ignored (`"  45M "` is
   45 minutes).
5. A value that is already a `timedelta` is returned unchanged (the same object).
6. Anything else is invalid and must fail through Click's normal mechanism so that
   `convert` raises `click.BadParameter`: the empty string, text with no unit (`"10"`), a unit
   with no number (`"h"`), unknown units (`"1x"`), whitespace between components
   (`"1h 30m"`), negative numbers (`"-5s"`) and malformed numbers (`"1.5.5h"`).
7. The error message is `<repr of the input> is not a valid duration.` (for example
   `'soon' is not a valid duration.`), so on the command line a bad value for
   `@click.option("--timeout", type=click.DURATION)` exits with code 2 and shows that message.
8. Works as an option type including when `default="30s"` is a string: the default is converted
   and the command callback receives a `timedelta`.

Existing behaviour and all existing tests must keep working.
