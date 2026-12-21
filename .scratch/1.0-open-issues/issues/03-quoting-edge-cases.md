# 03: The edge cases of quoted paths

Type: grilling
Status: open
Blocked by: 02

## Question

Triage P3 and its details are accepted. The review of the rule left these to decide:

- First: with P2 in place, is the lookup order enough without quotes? `big-update` and 1.0 resolve a text in order (a path reference from the root; then where the text stands: a member of the current class, a path from the current folder, the current namespace, the names the current folder sees; then a MATLAB name; then a folder path), which is why path against name caused few problems. The order picks a winner silently: `Odd.m.m` reached the method and never the file (CHF-19, gone with P2); `:mat:attr:` and `:mat:obj:` of `Cls.m` reach different objects; `mat:folder:: tools` picks `+tools/` over `tools/`. Quotes make the page say which; the order leaves it to the tool. Keep P3, or keep the order and add warnings where it decides between two objects?

- Directive options in MyST: ticket 01 found that MyST drops the quotes of a value that starts with one, and drops every option of a directive when text follows the closing quote. Its recommendation: no option depends on quotes.
- Hand-written objects that bring a collision back: `.. mat:function:: "Odd.m.m"` or `.. mat:function:: "+a/+b"` writes a reference that another object's text has. Refuse a hand-written path that reads as something else?
- A quoted path inside the content of a class directive, which becomes a member key today (`_member`).
- `my-tool` unquoted: a name with a character no MATLAB name has. Accepted as a name of an object without a file, or refused with a hint?
- A sidecar doc `Cls.m.md` shares its text and anchor with the member `md` of `Cls.m`.
- `mat.name_spacing` loses its purpose; `help_text._ambiguous` quotes a MATLAB name.
- The rest of the review's table of 20 examples that the details of P3 do not settle.

## Sources

- [triage P3 and its details](../triage.md#p-following-matlab)
- [the review of the quoting rule](../sources/quoted-paths-review.md), gaps 5, 9 and the table of examples
