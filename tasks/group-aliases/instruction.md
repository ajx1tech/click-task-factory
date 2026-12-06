# Add command aliases to Click groups

Allow a subcommand to be invoked under additional names, e.g. `git`-style `ls` for `list`.

## Requirements

1. `click.Command` (and so `Group`, `@click.command`, `@group.command`) accepts a new keyword
   argument `aliases`: an iterable of strings, stored as a tuple in `command.aliases`
   (default `()`).
2. When a `Group` looks up a command (`Group.get_command`), a name that is not a registered
   command name but is an alias of a registered command resolves to that command. A registered
   command name always wins over an alias, even if the alias belongs to a command registered
   earlier. If two commands claim the same alias, the one registered first wins.
3. When a command is invoked through an alias, everything downstream uses the **registered**
   name, not the alias: `ctx.invoked_subcommand` of the group, and `ctx.info_name` (and so the
   `Usage: cli list ...` line) of the subcommand. Invocations through a registered name behave
   exactly as before, including when one command is registered under several names.
4. In the group's `--help` output the *Commands* section labels a command that has aliases as
   `name (alias1, alias2)` using the alias order given; commands without aliases are labelled
   with the name only. Hidden commands remain hidden but can still be invoked via their aliases.
5. Unknown names still fail with the usual `No such command` error (exit code 2).

Existing behaviour and `to_info_dict()` output must not change, and all existing tests must keep
passing.
