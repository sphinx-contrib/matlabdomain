# Stable addresses keep the exact names of case twins

An HTML build writes a stable address file for each MATLAB name (`mat/name/<name>.html`) and each path reference (`mat/ref/<reference>.html`). Rule 5 of `output_names` escaped every upper-case letter of sibling names that are equal in lower case, so that no two files of one folder differ only in case. A review of PR 7 found what that does to an address: `CaseDemo` alone is `mat/name/CaseDemo.html`, but once `fork/casedemo.m` is documented too, `CaseDemo` becomes `mat/name/~43ase~44emo.html`. A saved link to `CaseDemo.html` then gives a 404 on Linux and opens `casedemo` on Windows and macOS. An address that changes when another object is added is not stable.

So stable addresses keep the exact names: rule 5 no longer runs for `mat/name/` and `mat/ref/`. `CaseDemo` is `mat/name/CaseDemo.html` and `casedemo` is `mat/name/casedemo.html`, whatever else is documented; the members `Circle.m.area` and `Circle.m.Area` keep their spelling too. The names of API pages keep rule 5, because they are not promised to be stable. Names or references that differ only in letter case, in one output folder, are **case twins**. Where the output folder ignores case, two twin files would be one, so there the twins share one chooser page, spelled as the first of them in sorted order (`CaseDemo` before `casedemo`), and every link to a twin leads to it. The file system of the folder decides, through a probe file, and not the name of the operating system: macOS can keep case apart, a Windows folder can too, and Linux can mount a drive that ignores it. Rules 6 and 7 now compare in lower case, so a folder and a file are never twins. The build gives no warning for twins, and one message at the verbose level when it merges them.

## Consequences

- On a file system that keeps case apart, an address depends only on its own name and suffix, and on no other object, except for the rare collisions that rules 6 and 7 settle.
- A site built where case is kept apart and copied to a file system that ignores case (unzipped on a Mac, synced to a Windows server) keeps only one of two twin files. The user guide says to deploy from where the site was built, or to build where it is served.
- There is deliberately no warning. A warning must name something the user can fix, and twins are valid MATLAB: MATLAB tells `area` from `Area`. A `-W` build would fail on a project that is right.
- The rule is part of the address format that cannot change after 1.0.0 without a major release. What a later change would break:

| Later change                                                   | What breaks                                                                                                                                                                                                                       | Size  |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| Change the fallback for twins on file systems that ignore case | Only the addresses of twins on such builds                                                                                                                                                                                        | small |
| Go back to escaping twins everywhere (rule 5 for addresses)    | Only the addresses of twins                                                                                                                                                                                                       | small |
| Always escape capital letters, twin or not                     | Every address with a capital letter, most class names: every saved link and every old copy of `objects.inv`. A later version could soften it by also writing the old addresses as redirect files, on a host that keeps case apart | wide  |

## Considered Options

- **Keep rule 5 for addresses** (the state before this decision). Rejected: an address changes when another object with a twin name is documented, which is what a stable address must not do.
- **Always escape capital letters in addresses.** Every address would be the same on every file system and no file could clash. Rejected: `mat/name/~43ircle.html` is an address nobody can read or type, and it gives up the plain address of most class names to settle a rare case.
- **Decide by the operating system** (`sys.platform`). Rejected: the case rule belongs to the folder, not the system, and a wrong guess either merges twins that need not be merged or writes one file over the other.
