# 05: Rows C: resolution and lookup

Type: grilling
Status: open

## Question

Decide C1, C3, C4, C5, C6 and C7.

C1 so far: `big-update` and 1.0 both find no base when a base class name is shared by two folders and is looked up from a class or namespace folder, without a warning. Under P1 its one exception applies (no search path), and inheritance has no chooser page. The recommendation is to keep the lookup and add a `mat.ambiguous` warning when a base cannot be decided.

## Sources

- [triage C](../triage.md#c-resolution-and-lookup)
- [the review feedback](../sources/pr-feedback-audit.md), #384, #386, #387
