# xx: The three skills go together

**What to build:** the three shipped skills are planned and built as one piece: `setting-up-a-project` (setting up the docs of a project), [`writing-help-text`](xx-writing-help-text.md) (writing its help text) and `migrating-from-0x` ([ticket 22 of big-update-try-2](../../big-update-try-2/issues/22-pr-21-migrating-from-0x-skill.md), PR 21, #404). "Together" may mean one PR, or separate PRs that follow one another; that is open.

Blocked by: [the argument sections](xx-argument-sections.md) and [the `arguments` blocks](xx-arguments-blocks.md), which `writing-help-text` writes to and `setting-up-a-project` points to.

Status: needs-triage

**Branch:** open; set with the number, when the tickets of the planning PR are put in order. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## What changes

- PR 21 (`migrating-from-0x`) no longer waits until after the stack: it is part of the stack, with the other two skills. Whether #404 is reopened or its branch is cut again from `1.0-rc` is open.
- The three skills hand over to one another: a project new to matlabdomain is set up, then its help text is written; a project on 0.x is migrated, then its help text is written. Each says where the next starts and copies none of the others' steps.

## Open

- [ ] One PR or three in order, and in which order.
- [ ] What `setting-up-a-project` changes for the argument sections and the `arguments` blocks.
- [ ] Whether #404 is reopened, or rebuilt on `1.0-rc`.

## Comments

- 2026-12-30: decided by the maintainer: setup, writing and migration go together, after Simulink.
- 2026-12-31: Simulink is out of 1.0.0 again ([map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md)); the skills no longer wait for it or teach it.
