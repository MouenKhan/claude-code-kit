# Feature request: due dates and repeating tasks

Users want deadlines and tasks that repeat (like "water the plants" every week).

## What to build

1. **Due dates.** `add "Pay rent" --due 2026-12-01` saves a due date.
   - `--due` also accepts the words `today` and `tomorrow`.
   - Only real calendar dates in `YYYY-MM-DD` form are valid. Anything else
     (`2026-02-30`, `12/01/2026`, `soon`) prints an error that contains the words
     `invalid date` to stderr, returns exit code 2, and saves nothing.

2. **Repeating tasks.** `add "Water plants" --due 2026-12-01 --every weekly`.
   - `--every` accepts `daily`, `weekly` or `monthly`. Any other value: error that
     contains `invalid repeat`, exit code 2, nothing saved.
   - `--every` without `--due` means the first due date is today.

3. **Completing a repeating task.** `done ID` marks it done (as now) **and** adds a
   new pending task with the same title and the same repeat rule, due on the next date
   of the series.
   - The next date is the first date in the series that is **after the old due date
     and after today**. So if a daily task was 5 days overdue, the new one is due
     tomorrow, not in the past.
   - Monthly tasks keep their original day of the month when they can: a task that
     started on Jan 31 is due Feb 28 (Feb 29 in a leap year), then Mar 31, then Apr 30.
   - Running `done` on a task that is already done prints `already done` to stderr,
     returns exit code 1, and creates nothing.

4. **Listing.** Each pending task line looks like this (parts in brackets only when
   they apply, in this order):
   `ID. [ ] Title (due YYYY-MM-DD) (every weekly) (overdue)`
   - Overdue means the due date is before today. Done tasks are never overdue.
   - Order: overdue tasks first, then by due date (earliest first), then tasks with
     no due date. Ties go by id.
   - `list --overdue` shows only pending overdue tasks (or `Nothing to do.`).
   - `list --all` keeps working and uses the same format (done tasks show `[x]`).

5. **Today.** For testing, if the environment variable `TINYTODO_TODAY` is set
   (`YYYY-MM-DD`), use it as today's date instead of the real date.

6. **Don't break anything.**
   - Old `todo.json` files (tasks without the new fields) must still load and work.
   - Every task must always have a unique id.
   - Existing commands and the existing tests must keep working.

`tinytodo.cli.main(argv)` must keep returning the exit code, as now.
