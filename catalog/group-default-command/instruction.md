# Add `default_command` to Click groups

When a user runs a group with no subcommand, Click prints help (or runs only the group callback
with `invoke_without_command=True`). Add an option that runs a chosen subcommand instead.

## Requirements

1. `click.Group` (and `@click.group`) accepts `default_command: str | None = None`, stored as
   `group.default_command`.
2. If a `default_command` is set and the user supplies no subcommand, the group callback runs
   first (as usual) and then the named subcommand runs with no arguments, exactly as if the user
   had typed its name. `ctx.invoked_subcommand` in the group callback is that command's name.
3. Options of the group itself are still parsed first (`cli --verbose` runs the group with
   `verbose=True` and then the default command). `--help` still shows the group help and does
   not run the default command.
4. If the user names a subcommand, that command runs and the default is not used. An unknown
   subcommand is still the usual `No such command` error (exit code 2).
5. If `default_command` names a command that is not registered, running the group without a
   subcommand fails with `No such command 'ghost'.` style usage error (exit code 2).
6. `default_command` takes precedence over `invoke_without_command=True`: the default command
   still runs.
7. A group with a default command does not print help for missing arguments (its
   `no_args_is_help` defaults to `False` unless set explicitly), and its usage line shows the
   subcommand as optional: `[COMMAND] [ARGS]...`.
8. Combining `default_command` with `chain=True` is not supported: `Group(...)` must raise
   `TypeError` (mentioning `chain`).

Groups without `default_command` behave exactly as before, and all existing tests must pass.
