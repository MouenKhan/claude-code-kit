---
name: build-feature
description: Build a feature from a written spec with tests first. Use when implementing a feature request or issue.
---

# Build a feature from a spec

Follow these steps in order. Don't skip any.

1. **Read.** Read the spec and every source file it touches. Read the existing tests.
2. **List the rules.** Write a numbered list of every rule in the spec, including
   error cases, exact output formats and "don't break anything" rules. Then add the
   edge cases the spec implies (empty input, invalid input, boundaries, repeated
   commands, backward compatibility).
3. **Tests first.** Write one or more failing tests for every rule on your list.
   Run them and confirm they fail for the right reason.
4. **Build.** Implement the smallest change that makes the tests pass. Keep the
   existing style. Run the full test suite after each step.
5. **Check yourself.** Before you finish, go through your rule list one by one and
   confirm each rule has a passing test. Look for: wrong exit codes, wrong error
   text, partial changes left behind on errors, boundary cases, broken backward
   compatibility.
6. **Finish.** Run the full test suite one last time. Report what you built and
   the final test count.
