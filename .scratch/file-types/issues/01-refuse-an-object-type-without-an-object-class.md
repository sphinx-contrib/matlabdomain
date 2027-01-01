# 01: Refuse an object type that has no object class

Status: needs-triage

## What

`filetype.classify_file` accepts a file type's answer whose object type has no object class. The index keeps it, and `ObjectStore.get` raises later, when a page asks for the object, far from the mistake.

No file type of matlabdomain does this. Only a new file type can, and custom file types are no public interface, so the first to meet it is whoever adds one: Simulink's, after 1.0.0.

- Refuse it where the file type is registered or the file is classified, with an error that names the file type and the object type.
- Say in the file-type contract that every object type a file type gives needs an object class, as a "be careful" for whoever adds a file type.

## Source

Decided "after" in the grilling of [ticket 05 of 1.0-open-issues](../../1.0-open-issues/issues/05-rows-c.md) on 2026-12-23 (triage row C6; #384).

[Map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md) made it the first step of [the Simulink work](../../simulink/issues/01-simulink-file-type.md) on 2026-12-31; both are after 1.0.0.
