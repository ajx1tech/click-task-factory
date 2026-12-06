# Add `conflicts_with` to Click options

Click has no built-in way to say that two options cannot be used together. Add a
`conflicts_with` argument to `click.Option` (and therefore `@click.option`) that rejects
conflicting options given on the command line.

## Requirements

1. `Option` accepts `conflicts_with`: an iterable of **parameter names** (the Python names, e.g.
   `"as_csv"` for `--csv` declared as `@click.option("--csv", "as_csv", ...)`). A single string is
   accepted as one name. It is stored on the option as a tuple in `option.conflicts_with`; the
   default is `()`.
2. If an option that declares `conflicts_with` is given **on the command line** together with
   any of the named parameters (also given on the command line), the command fails with a
   `click.UsageError` (exit code 2). The order of the two options on the command line does not
   matter.
3. The message is `Option '<a>' is mutually exclusive with option '<b>'.` where `<a>` is the
   first declared name of the option that declares the conflict and `<b>` the first declared
   name of the other option (for example `'--json'` and `'--csv'`), and nothing from the command
   callback runs.
4. Only the command line counts. A value that comes from an environment variable, a default or
   a default map never triggers a conflict.
5. Names in `conflicts_with` that do not match any option of the command are ignored.
6. It works for flags, options taking values, `multiple=True` and `count=True` options.
7. Declaring a conflict on one of the two options is enough; the other option does not need to
   repeat it.

`Option.to_info_dict()` and all other existing behaviour must stay exactly as it is, and all
existing tests must keep passing.
