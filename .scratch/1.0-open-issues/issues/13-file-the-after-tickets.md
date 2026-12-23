# 13: File the "after" rows as tickets

Type: task
Status: resolved
Blocked by: 04, 05, 06, 07, 08, 09, 10

## Question

For each row decided "after", write a ticket in a topic folder of `.scratch/` (`.scratch/<topic>/issues/NN-<slug>.md`, `Status: needs-triage` or `ready-for-agent`), following `.agents/issue-tracker.md`, and link it from the row's Decision cell.

## Sources

- [triage](../triage.md)
- `.agents/issue-tracker.md`

## Answer

Done on 2026-12-23. Four rows of [the triage](../triage.md) are decided "after". Each has a ticket, filed by the ticket that decided it, and its Decision cell links it. No ticket had to be written here.

| Row | Ticket                                                                                                                                    | Decided in                      |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| A1  | [arguments-blocks 01](../../arguments-blocks/issues/01-document-arguments-blocks.md), for `arguments` blocks only; the outputs are before | [ticket 04](04-rows-a-and-b.md) |
| B5  | [sidecars 01](../../sidecars/issues/01-warn-on-dead-fragment-links.md), which also holds Q57 of the lookup rules, a gap without a row     | [ticket 04](04-rows-a-and-b.md) |
| C6  | [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md)                                              | [ticket 05](05-rows-c.md)       |
| D1  | [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md)                                                                      | [ticket 06](06-rows-d-and-e.md) |

- **Status.** All four stay `needs-triage`: each leaves a choice for when its work starts.
- **Work put off without a row.** The lookup rules, the search path, ADR 0006 and the answers of the resolved tickets were searched for it. There is none but Q57.
- **They outlast this folder.** PR 22 removes `.scratch/1.0-open-issues/`. Each ticket states its own facts, so only its links to this folder have to become text then, which PR 22's box on dead links covers.
- **The blog (L4) is dropped.** [Ticket 10](10-rows-l-m-and-n.md) had decided it "after". The maintainer dropped it when this ticket was done: the ADRs record what is needed, and the specs and the tickets in the git history the rest. Its ticket is removed, and its two posts go with `big-update`.

Tickets 17, 18 and 19 are still open. If one of them decides something "after", it files the ticket itself, as the others did.
