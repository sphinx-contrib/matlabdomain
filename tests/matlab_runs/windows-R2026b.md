# MATLAB on PCWIN64: encoding, `genpath` and letter case

Written on 2026-12-24 by [windows_checks.m](windows_checks.m).
Paths are relative to the example's folder and written with `/`.
"In code" is a call in a function file of its own.

```
version                                      -> 26.2.0.3491903 (R2026b) Update 4
computer                                     -> PCWIN64
system                                       -> Microsoft Windows [Version 10.0.26200.10191]
```

## 1. The encoding of a code file

```
DefaultCharacterSet                          -> UTF-8
locale: ctype, encoding                      -> en_US.UTF-8, UTF-8
ANSI code page of Windows (ACP)              -> 1252
With this code page the run cannot tell "the ANSI code page" from
"always windows-1252": that needs a system with another one.
Each file has the bytes in its help line and in a text of its code; the
numbers are the codes above 127 that MATLAB reads there.
zqlat (E9: e acute in 1252 and in 8859-1)
  help                                       -> 233
  in the code                                -> 233
zqeuro (80: euro in 1252, a control in 8859-1)
  help                                       -> 8364
  in the code                                -> 8364
zqquote (93 94: quotes in 1252, controls in 8859-1)
  help                                       -> [8220 8221]
  in the code                                -> [8220 8221]
zqboth (93 94 E9: quotes, and a letter from C0 up)
  help                                       -> [8220 8221 233]
  in the code                                -> [8220 8221 233]
zqcapital (80 20 C0: euro, and a letter from C0 up)
  help                                       -> [8364 192]
  in the code                                -> [8364 192]
zqsign (93 20 A9: a quote, and a sign below C0)
  help                                       -> [8220 169]
  in the code                                -> [8220 169]
zqhelpboth (93 94 E9 only in the help)
  help                                       -> [8220 8221 233]
  in the code                                -> []
zqcodeboth (93 94 E9 only in the code)
  help                                       -> zeros(1,0)
  in the code                                -> [8220 8221 233]
zqnone (81: not in 1252, a control in 8859-1)
  help                                       -> 129
  in the code                                -> 129
zqutf (C3 A9: valid UTF-8)
  help                                       -> 233
  in the code                                -> 233
zqmixed (C3 A9 and E9: not valid UTF-8 as a whole)
  help                                       -> [195 169 233]
  in the code                                -> [195 169 233]
zqbom (a UTF-8 mark, then C3 A9)
  help                                       -> 233
  in the code                                -> 233
zqbombad (a UTF-8 mark, then E9)
  help                                       -> zeros(1,0)
  in the code                                -> ERROR MATLAB:m_illegal_character: Error: File: p/zqbombad.m Line: 1 Column: 1 Invalid text character. Check for unsupported symbol, invisible character, or pasting of non-ASCII characters.
zqlate (E9 only after 150 kB of ASCII)
  help                                       -> zeros(1,0)
  in the code                                -> 233
```

## 2. The order of genpath

```
made:    b | C | a | Z | _u | 10 | 2 | -d | a-b | a b | a.b | a_b | aB | éz | ez | .hidden | a/Y | a/x | a/x/deep | C/k | C/J | private | private/sub | @zqc | @zqc/sub | +zqn | +zqn/sub | resources | resources/sub
genpath: . | -d | .hidden | 10 | 2 | C | C/J | C/k | Z | _u | a | a/Y | a/x | a/x/deep | a b | a-b | a.b | aB | a_b | b | ez | éz
Left out: private | private/sub | @zqc | @zqc/sub | +zqn | +zqn/sub | resources | resources/sub
top folders are in order of character code   -> yes
  in that order after lower()                -> no
  in that order after upper()                -> no
  in the order of dir()                      -> yes
each folder is followed by its subfolders    -> yes
```

## 3. Letter case

```
the file system folds case                   -> yes

A folder of the path; on disk it is CaseDir.
-- addpath CaseDir
in path                                      -> CaseDir
pwd                                          -> cur
zqincase() in code                           -> CaseDir/zqincase.m
which zqincase                               -> CaseDir/zqincase.m
which -all zqincase                          -> CaseDir/zqincase.m
-- addpath CASEDIR
in path                                      -> CaseDir
pwd                                          -> cur
zqincase() in code                           -> CaseDir/zqincase.m
which zqincase                               -> CaseDir/zqincase.m
which -all zqincase                          -> CaseDir/zqincase.m
-- addpath CaseDir, CASEDIR
in path                                      -> CaseDir
pwd                                          -> cur
zqincase() in code                           -> CaseDir/zqincase.m
which zqincase                               -> CaseDir/zqincase.m
which -all zqincase                          -> CaseDir/zqincase.m
-- cd CASEDIR
in path                                      -> (nothing)
pwd                                          -> CaseDir
zqincase() in code                           -> CaseDir/zqincase.m
which zqincase                               -> CaseDir/zqincase.m
which -all zqincase                          -> CaseDir/zqincase.m

The name of a file; p is on the path.
zqlower() in code                            -> zqlower.m
  exist, which zqlower                       -> 2, p/zqlower.m
ZqLower() in code                            -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'ZqLower'.
  exist, which ZqLower                       -> 2, p/zqlower.m
ZqUpper() in code                            -> ZqUpper.m
  exist, which ZqUpper                       -> 2, p/ZqUpper.m
zqupper() in code                            -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'zqupper'.
  exist, which zqupper                       -> 2, p/ZqUpper.m
ZqClass() in code                            -> object of class ZqClass
  exist, which ZqClass                       -> 2, p/ZqClass.m
zqclass() in code                            -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'zqclass'.
  exist, which zqclass                       -> 2, p/ZqClass.m
ZqFolder() in code                           -> object of class ZqFolder
  exist, which ZqFolder                      -> 2, p/@ZqFolder/ZqFolder.m
zqfolder() in code                           -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'zqfolder'.
  exist, which zqfolder                      -> 2, p/@ZqFolder/ZqFolder.m
zqspace.f() in code                          -> +zqspace/f.m
ZqSpace.f() in code                          -> ERROR MATLAB:undefinedVarOrClass: Unable to resolve the name 'ZqSpace.f'.
zqspace.F() in code                          -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'zqspace.F'.
ZqPriv() from p, on disk private/zqpriv.m    -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'ZqPriv'.
help ZQLOWER                                 -> --- ZQLOWER not found. Showing help for zqlower instead. --- Help of zqlower.m.

Two files whose names differ only by case, in two folders of the path.
-- path: a, b
zqtwin() in code                             -> a/zqtwin.m
  which -all zqtwin                          -> a/zqtwin.m
ZqTwin() in code                             -> b/ZqTwin.m
  which -all ZqTwin                          -> b/ZqTwin.m
ZQTWIN() in code                             -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'ZQTWIN'.
  which -all ZQTWIN                          -> a/zqtwin.m ; b/ZqTwin.m
-- path: b, a
zqtwin() in code                             -> a/zqtwin.m
  which -all zqtwin                          -> a/zqtwin.m
ZqTwin() in code                             -> b/ZqTwin.m
  which -all ZqTwin                          -> b/ZqTwin.m
ZQTWIN() in code                             -> ERROR MATLAB:UndefinedFunction: Unrecognized function or variable 'ZQTWIN'.
  which -all ZQTWIN                          -> b/ZqTwin.m ; a/zqtwin.m
```
