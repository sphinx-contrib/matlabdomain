# 03: The edge cases of quoted paths

Type: grilling
Status: open
Blocked by: 02

## Question

Triage P3 and its details are accepted. The review of the rule left these to decide:

- Hand-written objects that bring a collision back: `.. mat:function:: "Odd.m.m"` or `.. mat:function:: "+a/+b"` writes a reference that another object's text has. Refuse a hand-written path that reads as something else?
- A quoted path inside the content of a class directive, which becomes a member key today (`_member`).
- `my-tool` unquoted: a name with a character no MATLAB name has. Accepted as a name of an object without a file, or refused with a hint?
- A sidecar doc `Cls.m.md` shares its text and anchor with the member `md` of `Cls.m`.
- `mat.name_spacing` loses its purpose; `help_text._ambiguous` quotes a MATLAB name.
- The rest of the review's table of 20 examples that the details of P3 do not settle.

## Sources

- [triage P3 and its details](../triage.md#p-following-matlab)
- [the review of the quoting rule](../sources/quoted-paths-review.md), gaps 5, 9 and the table of examples
