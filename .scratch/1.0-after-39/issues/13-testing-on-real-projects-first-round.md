# 13: Testing on real projects, first round

Type: grilling
Status: open
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the first round of testing on real projects](../../1.0-stack/issues/xx-real-projects-first-round.md) do? Which projects, set up by hand since the skills are not on `1.0-rc` yet; how the maintainer sees the sites (served on this machine, or published); what is written down from a look and where the findings go; whether the sites come before the docs grilling (08), so that it can use them; on Linux, on the Windows machine with MATLAB, or both.

If a site shows a problem of [sidecars 01 or 02](05-sidecars-before-or-after.md), this grilling may bring that ticket before 1.0.0; it is the only way back in.

## Sources

- [The second round](10-testing-on-real-projects.md), which builds on this one.
- `update-gh-pages.sh` in the workspace (`--serve`); `test_slow/repos/`; [the release steps](../../release-1.0.0/issues/01-release-steps.md) (#357).

## Comments

- 2027-01-01, a fact for this grilling, from [ticket 09](09-the-three-skills-together.md): `setting-up-a-project` is on `1.0-rc` already (with its napoleon steps, until the argument sections); only `writing-help-text` and `migrating-from-0x` are not. The stack ticket says "the skills are not on `1.0-rc` yet".
