# MATLAB checks 4: a method file's help (B4), non-ASCII names (B3), the signature `help` shows (A1)

Run on 2026-12-22 for ticket 04 of the 1.0 open issues, with the `matlab` MCP server (R2026b Update 4); checks 1 and 3 also with R2024b Update 10 and R2025b Update 5. Files in a scratch folder `$D` on the path. Output is trimmed to the text; `<strong>` tags are left out.

## 1. Which block is the help (B4, CHF-31)

Files:

- `@Dial/Dial.m`: `classdef Dial` with a constructor.
- `@Dial/turn.m`: `% BEFORE block of turn`, `function turn(o)`, `% AFTER block of turn`, `end`.
- `@Dial/spin.m`: `function spin(o)`, `% AFTER only, spin`, `end`.
- `@Dial/push.m`: `% BEFORE only, push`, `function push(o)`, `end`.
- `ff.m`: a function file with a block before and a block after `function`.
- `gg.m`: a function file with a block before `function` only.
- `Knob.m`: `classdef Knob` whose method `twist` has a block before and after its `function` line, and whose method `pull` has a block before only.

The same in R2024b, R2025b and R2026b:

```
help Dial.turn   -> BEFORE block of turn
help Dial.spin   -> AFTER only, spin
help Dial.push   -> BEFORE only, push
help ff          -> BEFORE block of ff
help gg          -> BEFORE only, gg
help Knob.twist  -> AFTER block of twist
help Knob.pull   -> Knob/pull is a function.
                        pull(o)
```

Results:

- A method file is read as a function file: the block before `function` wins over the block after, and either is the help when it is the only one.
- A method in a `classdef` takes only the block after its `function` line; a block before it is not its help.
- matlabdomain does the same: `tests/test_m_parser.py` (`lead-wins`, `test_a_method_takes_only_the_block_after`) and CH-HELP-04. The run of 2026-12-13 recorded in CHF-31 (R2026b Update 1) agrees.

## 2. Non-ASCII names (B3, CHF-21)

Files: `données/fdon.m` (a function with help, the folder added to the path), `+géo/g.m`, `café.m`, and an empty `+ok/dé/`.

```
fdon()                    -> fdon ran
which fdon                -> /tmp/md04b/données/fdon.m
help fdon                 -> fdon help.
what(données).m           -> fdon.m
what($D).packages         -> géo, ok
what($D).m                -> café.m
feval('géo.g')            -> MATLAB:feval:invalidFunctionName: Invalid function name 'géo.g'.
feval('café')             -> MATLAB:feval:invalidFunctionName: Invalid function name 'café'.
which café                -> /tmp/md04b/café.m
isvarname('données')      -> false
meta.package.fromName('géo') -> empty
```

Results:

- A plain folder may have any name: a function in `données/` runs, and `which` prints the folder name as it is, with no encoding.
- A non-ASCII namespace or file name is not callable, though `what` lists it, as the lookup rules say (section 5.1, rule 1; section 5.2, rule 3).
- MATLAB has no web addresses, `objects.inv` or HTML ids, so it defines none of the three encodings of CHF-21; P1 does not apply to them.

## 3. The signature `help` shows (A1, CHF-10)

Files: `nohelp2.m` (`function [total, count] = nohelp2(x, y)`, no help), `withhelp.m` (the same outputs, with help), `vout.m` (`function varargout = vout(varargin)`), `brk.m` (`function [r] = brk(x)`), `argsonly.m` (`function r = argsonly(x, opts)` with an `arguments` block: `x (1,:) double {mustBePositive} = 1 % The input.` and `opts.Name (1,1) string = "a" % A name.`, no help), `argshelp.m` (the same with help), and a class whose method is `function [a, b] = surfaceq(o, k)`, no help.

R2026b:

```
help nohelp2   -> nohelp2 is a function.
                      [total, count] = nohelp2(x, y)
help withhelp  -> withhelp Sum things.
help vout      -> vout is a function.
                      varargout = vout(varargin)
help brk       -> brk is a function.
                      [r] = brk(x)
help argsonly  -> argsonly is a function.
                      r = argsonly
                      r = argsonly(x)
                      r = argsonly(___, Name, Value)
help argshelp  -> argshelp Has help.
help Shape3.surfaceq -> Shape3/surfaceq is a function.
                            [a, b] = surfaceq(o, k)
```

R2024b and R2025b give the same for `nohelp2`, `brk` and the method, but for `argsonly`:

```
help argsonly  -> argsonly is a function.
                      r = argsonly(x, opts)
```

Results:

- `help` shows a signature only when the function has no help text. It shows the outputs, as written in the `function` line: `[total, count] = f(x, y)`, `[r] = f(x)`, `varargout = f(varargin)`.
- From R2026b (not in R2024b or R2025b, nor in R2024a or R2026a: [checks 10](matlab-checks-10.md), section 5), a function with an `arguments` block and no help gets syntax lines made from the block: one per optional input, and `(___, Name, Value)` for name-value arguments. The defaults, validators and comments of the block are not shown in any of the three releases.
- `help` never shows a signature beside help text, so MATLAB defines no form for a documented function's signature line; it uses `[out] = f(in)` where it shows one.

## 4. The default encoding (B2, CHF-06)

R2026b on Linux, `feature('DefaultCharacterSet')` is `UTF-8`. Both files hold the help line `% Café ...`: in `lat.m` the é is the byte `0xE9` (ISO-8859-1), which is not valid UTF-8; in `utf.m` it is the bytes `0xC3 0xA9` (UTF-8).

```
help lat -> Café in latin-1.      (the character U+00E9)
help utf -> Café in UTF-8.
```

R2024b Update 10 and R2025b Update 5 give the same, with `DefaultCharacterSet` `UTF-8`.

Result: a file that is not valid UTF-8 is read as ISO-8859-1 on Linux, in all three releases, as `matlab_src_fallback_encoding = None` does (`docs/reference/configuration.rst`). MATLAB has no setting that names the encoding of the code files, so another value of `matlab_src_fallback_encoding` has no MATLAB counterpart. Windows' ANSI code page was not checked.

Corrected on 2026-12-23: this holds for these files only. MATLAB guesses the encoding of a file that is not valid UTF-8 from its bytes, and `0xE9`, the only one tried here, is `é` in windows-1252 and in ISO-8859-1. With the locale `en_US.UTF-8`, a file with `0x93` and `0x94` is read as windows-1252 (`“”`), and one that also has `0xE9` as ISO-8859-1 (U+0093, U+0094). With the locale `C` such bytes are U+FFFD in some files. See [the Linux record](linux-R2026b.md), section 1; R2024b gives the same as that record.

## 5. An unclosed block comment (for A6: tree-sitter-matlab 1.3.5)

`blockCommentIncomplete.m` of the characterization project `_classify_cases`: `%{` and one line of text, never closed. R2026b:

```
blockCommentIncomplete  -> MATLAB:m_unterminated_block_comment: File: blockCommentIncomplete.m Line: 3 Column: 1
                           Unterminated %{ block. Use %} to terminate.
help blockCommentIncomplete -> {
checkcode               -> INBLK line 2: A block comment is unterminated at the end of the file.
```

Result: MATLAB reads it as a syntax error at line 3. With tree-sitter-matlab 1.3.5, matlabdomain warns `blockCommentIncomplete.m has a syntax error at line 3` (`mat.invalid_matlab`), which 1.3.4 did not: the new warning is MATLAB's.

## 6. The longest name in R2026b (for P4)

```
namelengthmax -> 2048      (R2026b Update 4)
```

Result: the same as from R2025a, as the lookup rules have it (section 5.1, rule 1), so making R2026b a supported release changes no naming rule found so far.
