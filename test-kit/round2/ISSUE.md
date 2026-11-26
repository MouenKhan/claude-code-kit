# Feature request: tags and a search filter

Users have many tasks now. They want to tag them and search them.

## What to build

1. **Tags on add.** `add "Pay rent" --tag home --tag money` (the flag can repeat).
   - A tag name is 1 to 20 characters: lowercase letters, digits and `-` only.
     Anything else prints an error that contains `invalid tag` to stderr, returns exit
     code 2, and saves nothing.
   - The same tag given twice is stored once.

2. **Tag and untag.** `tag ID NAME [NAME ...]` adds tags to a task. `untag ID NAME [NAME ...]`
   removes them.
   - Unknown id: `No task with id ID` to stderr, exit code 1.
   - Invalid tag name: same rule as above (`invalid tag`, exit 2, nothing saved).
   - Removing a tag the task doesn't have is fine (exit 0).

3. **Listing format.** Tags show right after the title, in the order they were added,
   each with a `#`:
   `ID. [ ] Title #home #money (due YYYY-MM-DD) (every weekly) (overdue)`

4. **Search.** `list --where "QUERY"` shows only tasks that match the query. It works
   together with the other list options (`--all`, `--overdue`): a task must pass all of them.
   Sorting stays the same.

   Terms:
   | Term | Matches |
   |---|---|
   | `tag:NAME` | tasks with that tag |
   | `title~TEXT` | title contains TEXT, ignoring case. TEXT may be in double quotes to include spaces: `title~"pay rent"` |
   | `due<DATE`, `due<=DATE`, `due>DATE`, `due>=DATE`, `due=DATE` | compares the due date. DATE is `YYYY-MM-DD`, `today` or `tomorrow` |
   | `overdue` | pending tasks with a due date before today |
   | `done` | done tasks |
   | `repeat` | tasks with a repeat rule |

   Operators: `not`, `and`, `or`, and parentheses.
   - Precedence: `not` binds tightest, then `and`, then `or`.
     So `tag:a or tag:b and tag:c` means `tag:a or (tag:b and tag:c)`.
   - Two terms side by side with no operator mean `and`: `tag:home overdue`.
   - Operator words are not case sensitive: `AND`, `Or`, `NOT` work.
   - A task with no due date never matches a `due` comparison. So `not due<2026-12-01`
     does match it.
   - A bad query (unknown term, a bad date, unbalanced parentheses, a missing operand,
     an empty query) prints an error that contains `invalid query` to stderr and returns
     exit code 2.

5. **Repeating tasks keep their tags** when `done` creates the next one.

6. **Don't break anything.** Old `todo.json` files without tags must still load.
   Existing commands and tests must keep working.
