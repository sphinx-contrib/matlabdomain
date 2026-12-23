# 03: The edge cases of quoted paths

Type: grilling
Status: resolved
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

## Answer

Settled with the maintainer on 2026-12-22, in the same talk as ticket 02. The decision is [the lookup rules](../lookup-rules.md). Decides the details of triage row **P3**.

- **Quotes go.** A page writes a path with a leading `/` (from the project root), `./` or `../` (from the current folder); any other text is a MATLAB name. The path reference itself starts with `/`, so text written on a page, the identity and `objects.inv` are the same (rules 1 to 4 of section 6, section 9).
- **The lookup order stays**, with today's folder step dropped (section 7). A bare `tools` no longer finds `tools/`.
- **MyST options** (ticket 01): no option depends on quotes any more. What markup outside matlabdomain still changes is in section 11, known issues.
- **Hand-written objects**: a hand-written path that names nothing is refused; an object without a file is written by MATLAB name only; `my-tool` may be one when no `my-tool.m` is in the index (section 6, rule 3).
- **Inside class content** a name is a member key and never starts with `/` (rule 13); members no file declares are described objects there (rule 5).
- **Sidecar docs** take their path literally; their anchor is `mat-sidecar-…` and cannot meet an object's (sections 8 and 9).
- `mat.name_spacing` is dropped; advice prints path references with their `/` (section 9).
- The rest of the review's table is covered by sections 6 and 7; the reviews that checked the rules are listed in ticket 02's answer.
