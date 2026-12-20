# Lessons of the agent reviews

One line for each thing that a finding of an agent review showed, and that the author's side can catch before the push. The session that starts a PR adds the lessons of the PR below, and reads the whole file. Keep a line only while it still changes what a session does.

## From PR 1 (#381)

- A PR that removes or renames something a user types (a setting, a directive, a role) searches `README.rst`, the package's `project.readme`, for it, and says there what no longer holds.
- A rule that checks a result against reserved values checks the result as the last step leaves it. A test combines that last step (such as shortening a long name) with each reservation.
- Run `uv run pyright --pythonplatform Windows` as well as `uv run pyright`: a `skipif(not hasattr(os, ...))` does not narrow `os` for pyright; `sys.platform` does.

## From PR 2 (#384)

- A rule whose reason is what MATLAB allows or refuses is tried in MATLAB before it is built, with each kind it covers side by side (a property, a method, an event, an enumeration member), and the spec gives the release it was tried in.

## From PR 3 (#385)

- A rule that decides when a page is written again reads its fields from every spec that shows them (a link's title in `domain.md` shows a folder's synopsis, platform and deprecation), not only from the spec of its own module.
- A test that a change leaves a page alone changes the very thing the rule compares (the chosen description), so that it would fail if the rule ignored a field; adding a second description beside the first changes nothing the rule reads.
