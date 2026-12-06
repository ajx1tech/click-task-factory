# Add `click.echo_json`

Add a helper that pretty-prints data as JSON the same way `click.echo` prints text.

## Requirements

Add `echo_json` to `click/utils.py` and export it as `click.echo_json`.

```python
def echo_json(obj, *, indent=2, sort_keys=True, file=None, err=False, color=None) -> None
```

1. Everything after `obj` is keyword-only (`click.echo_json({}, 2)` raises `TypeError`).
2. The JSON text is followed by one newline and written with `click.echo`, so `file`, `err`
   and `color` have the same meaning as for `click.echo`. `err=True` writes to stderr.
3. `indent=2` and `sort_keys=True` by default. With `indent=None` the output is compact on one
   line with separators `,` and `:` (no spaces), e.g. `{"a":[1,2],"b":1}`. Any other `indent`
   is passed through to `json.dumps`.
4. Non-ASCII characters are written as-is, not as `\uXXXX` escapes.
5. These extra types are supported anywhere inside the data: `datetime.datetime`, `date` and
   `time` become their ISO 8601 string (`isoformat()`); `pathlib.PurePath` objects and
   `uuid.UUID` become `str(value)`; `set` and `frozenset` become lists sorted ascending.
6. Any other value that `json` cannot encode raises `TypeError` and **nothing** is printed.

Existing behaviour must not change and all existing tests must keep passing.
