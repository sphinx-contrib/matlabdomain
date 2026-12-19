# Lessons of the agent reviews

One line for each thing that a finding of an agent review showed, and that the author's side can catch before the push. The session that starts a PR adds the lessons of the PR below, and reads the whole file. Keep a line only while it still changes what a session does.

## From PR 1 (#381)

- A PR that removes or renames something a user types (a setting, a directive, a role) searches `README.rst`, the package's `project.readme`, for it, and says there what no longer holds.
- A rule that checks a result against reserved values checks the result as the last step leaves it. A test combines that last step (such as shortening a long name) with each reservation.
- Run `uv run pyright --pythonplatform Windows` as well as `uv run pyright`: a `skipif(not hasattr(os, ...))` does not narrow `os` for pyright; `sys.platform` does.
