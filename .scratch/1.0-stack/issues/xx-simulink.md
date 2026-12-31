# xx: PR xx: Simulink models in 1.0.0

**What to build:** matlabdomain documents Simulink models, libraries and subsystem files (`.slx` and `.mdl`) next to MATLAB code, as GitHub [#409](https://github.com/sphinx-contrib/matlabdomain/issues/409) asks. Simulink is added as a file type that changes no core module. Not settled yet: the ticket needs a grilling session (`/grill-with-docs`) before it is ready, and may become more than one PR.

Blocked by: nothing of the planning PR. It comes before the skills ([the skills together](xx-skills-together.md)), because Simulink changes what the skills say and do.

Status: needs-triage

**Branch:** open; set with the number, when the tickets of the planning PR are put in order. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## What is known

- On 2026-11-24 the maintainer took Simulink out of 1.0.0 and put it on the branch `simulink` (at `b81df51`): its code sat in about 100 functions and classes of 14 core files. The intent of the file-type registry is that a new file type is an easy add; Simulink returns redesigned, as an add, not as it was.
- On 2026-12-12 the maintainer said the file-type contract "shall be ready" for Simulink, `.slx` and `.mdl` both.
- The branch `simulink` shows what Simulink needed; it is a reference for behaviour, not code to bring over.
- [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md) says Simulink's file type is the first to meet an object type without an object class.

## Open for the grilling

- [ ] What a page shows of a model, a library and a subsystem file, and what the API check counts.
- [ ] Whether reading a model needs MATLAB, or only the files; and what a build does without MATLAB.
- [ ] What the file-type contract lacks for Simulink, and whether file-types 01 joins this ticket.
- [ ] How the quickstart, `scmd apidoc` and the skills change for a project with models.
- [ ] One PR, or several.
- [ ] The real projects with models that test it ([testing on real projects, second round](xx-real-projects.md)).

## Comments

- 2026-12-30: the maintainer brings Simulink into the stack of 1.0.0, before the skills, because it affects them. This replaces the decision of 2026-11-24 that Simulink is not part of 1.0.0, and the "Out of scope" line of the spec.
