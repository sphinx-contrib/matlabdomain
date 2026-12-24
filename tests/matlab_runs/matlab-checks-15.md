# Checks 15: whose help a comment is when members, comments or the keyword share a line (PR 24)

Run on 2026-12-23 for the agent review of PR 24, on Linux, with [form_feed_members.m](form_feed_members.m), which holds the examples. `<c>` stands for the character. `none` means that `help` found no help text. "Own" is a comment after the member `A`, "note" one before it on the same line. R2026b Update 4 and R2024b Update 10 print the same:

```
no such character
  help above, B; A: A: none; B: Above.
  keyword; A, own: A: none; B: none
  keyword, A, own: A: none; B: none
  A; B, comment inside B: A: A -  Inside.; B: none
  B over two lines; A, own: A: none; B: none
  help inside B over two lines; A, own: A: none; B: B -  Inside.
U+000B
  keyword, note, A, own: A: none
  keyword, note, A: A: none
  keyword, A, own: A: none
  help above, keyword, note, A, own: A: none
  note, A, own: A: none
  note, A: A: none
  closer, A, own: A: none
  help above, note, A, own: A: none
  B, note, A, own: A: none; B: B -  Note.<c>A = 1 % Own.
  B, note, A: A: none; B: B -  Note.<c>A = 1
  B, A, own: A: none; B: B -  Own.
  help above, B, note, A, own: A: none; B: Above.
  A, comment inside, own: A: A -  Inside.<c>2]; % Own.
  A, comment inside: A: A -  Inside.<c>2];
  A, two comments inside, own: A: A -  Inside.<c>2 % Two.<c>3]; % Own.
  A inside, B, own: A: A -  Inside.<c>2]; B = 2 % Own.; B: none
  A, own, B on the next line of code, own: A: A -  Own.<c>B = 2 % Two.; B: none
  enumeration, keyword, note, A, own: A: none
  enumeration, B, note, A, own: A: none; B: B -  Note.<c>A % Own.
  abstract method, keyword, note, A, own: A: none
  abstract method, B, note, A, own: A: none; B: none
U+000C
  keyword, note, A, own: A: none
  keyword, note, A: A: none
  keyword, A, own: A: none
  help above, keyword, note, A, own: A: none
  note, A, own: A: none
  note, A: A: none
  closer, A, own: A: none
  help above, note, A, own: A: none
  B, note, A, own: A: none; B: B -  Note.<c>A = 1 % Own.
  B, note, A: A: none; B: B -  Note.<c>A = 1
  B, A, own: A: none; B: B -  Own.
  help above, B, note, A, own: A: none; B: Above.
  A, comment inside, own: A: A -  Inside.<c>2]; % Own.
  A, comment inside: A: A -  Inside.<c>2];
  A, two comments inside, own: A: A -  Inside.<c>2 % Two.<c>3]; % Own.
  A inside, B, own: A: A -  Inside.<c>2]; B = 2 % Own.; B: none
  A, own, B on the next line of code, own: A: A -  Own.<c>B = 2 % Two.; B: none
  enumeration, keyword, note, A, own: A: none
  enumeration, B, note, A, own: A: none; B: B -  Note.<c>A % Own.
  abstract method, keyword, note, A, own: A: none
  abstract method, B, note, A, own: A: none; B: none
```

Result: `help` goes by the lines between LFs, as in [matlab-checks-14.md](matlab-checks-14.md). A member with anything before it on its line (the block's keyword, a comment, another member or the end of one) has no help text, not from its own comment and not from the block above. The first comment on a line belongs to the member that starts the line, also when it stands inside that member or inside the next one. This holds without a form feed or a vertical tab too.

`parse` follows this. It differs in two details. It gives the first comment alone, where `help` goes on to the LF. And it gives an abstract method the comment on its line, where `help` shows none; `B(x) % Note.` has none in MATLAB without a form feed too. `help` shows nothing for an event, so the script has none: `parse` treats an event as a property.
