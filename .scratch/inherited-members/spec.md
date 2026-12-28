# Spec: inherited members in 1.0

Decided by the maintainer on 2026-12-26 in a design session. It replaces what PR 30 grew from one review finding after another. The reasons are in [ADR 0007](../../.agents/adr/0007-list-inherited-members.md), the words in [GLOSSARY.md](../../GLOSSARY.md), what MATLAB does in [matlab-runs.md](matlab-runs.md). PR 30 builds all of it ([its ticket](../1.0-stack/issues/08-pr-30-members-and-signatures.md)).

## Problem

The author of a class hierarchy has a choice of two pages for a subclass: one that says nothing about what it inherits, or one that repeats the help of every superclass. A project with many mixins cannot afford the second. What a name links to depends on the setting too, and with the setting on, a name that no page describes gives a dead link.

## Design

The examples use `Boiler < Tank`. `Tank` declares the methods `level` and `drain`, and `Boiler` the property `level`.

### What a class's page shows

1. With `:members:`, the last section of the members is "Inherited Members", the **inherited list**. It has one line for each superclass of the project that declares members the class inherits: "From `Tank`: `Volume`, `drain()`". A member that the class overrides is not in it, and each member is in it once, on the line of the class MATLAB takes it from.
2. The direct superclasses come first, in the order after the `<`, then their superclasses. `Dia < Left & Right`, both `< Top`, has the lines `Left`, `Right`, `Top`. This is the order of the lines only; it decides no owner.
3. In a line, properties come first, then methods with `()`, then events.
4. The options of the class filter the list as they filter its own members: access, `:undoc-members:`, `:exclude-members:`, and the names of `:members: a, b`. An inherited name in `:members:` is a known one and gives no warning.
5. A name links to what `Boiler.<name>` finds (below). When no page describes that, the name is text, without a warning.
6. A superclass outside the project (`handle`, `matlab.mixin.Copyable`, a class of another toolbox) is named in the "Bases:" line and nowhere else.

### The option and the setting

Each works alone.

| Written                           | The class's page                                                                                                |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| nothing                           | the inherited list                                                                                              |
| `:inherited-members:`             | full descriptions                                                                                               |
| `:inherited-members: Tank`        | full descriptions, but the members from `Tank`, and from its superclasses through it, are in the inherited list |
| `:no-inherited-members:`          | the inherited list, whatever the project's default is                                                           |
| `matlab_inherited_members = True` | full descriptions for every class, those of the API pages too                                                   |

`scmd apidoc` writes none of these. `inherited-members` in `autodoc_default_options` works as the option does. The warning that the option needs the setting goes. There is no value that turns the list off; one can be added later without breaking anything.

A **full description** is the one of PR 30: in the section of its kind, under the class that inherits it, with the line "Inherited from" and the help text of the class that declares it.

### Addresses

1. A full description of `drain` has the path `/Boiler.m.drain`, its anchor, its index entry and its stable addresses, as in PR 30.
2. Where the class has a property and a method of one name and at least one is inherited, the class's own has the path, else the property has it. The other is shown without an address, an index entry or an entry in `objects.inv`. So in another project the name `Sub.level` finds the one with the path, whatever the role: `` :mat:meth:`Sub.level` `` finds the property there, where this project finds the method. This is accepted for 1.0.0 (the maintainer's decision of 2026-12-27); an entry for the other one could be added later.
3. No path has an `@` for a declaring class. `/Boiler.m.level@Tank` is a path that finds nothing.
4. The inherited list makes no address, no index entry and no entry in `objects.inv`.
5. A property and a method file in one class folder keep what PR 30 gives them: `/@Tank/Tank.m.level` and `/@Tank/level.m`.

### What a name finds

`Boiler.drain`, `/Boiler.m.drain`, and `drain` in the help text or the content of `Boiler` find the inherited member, whatever the option and the setting. The link goes to the first of these that a page describes:

1. the member under `Boiler`, described in full or by hand;
2. the member of the class that declares it, `/Tank.m.drain`.

Else it is a link without a target, with the warning that such a link has today. A description on a class in between is not looked for.

- An inherited member comes before a function of the same name, in "See also" and in automatic links, as in MATLAB. (`findings.md` of the PR 30 session expected the function.)
- `Boiler.level` finds the property for `:mat:attr:` and `:mat:const:`, and the method for every other role, so `:mat:meth:` links to `/Tank.m.level`.
- From another project, `Boiler.drain` is found only when a page of this one describes it under `Boiler`. Otherwise that project writes `Tank.drain`.

### A role that takes no member

Decided by the maintainer on 2026-12-27, after rounds 7 to 14 of the agent review of PR 421. A first rule of rounds 10 to 14 had the link go to a member when no project had the class or the function; every exception it needed (members that no page describes, names of `matlab_external_names`, other projects) brought new faults, and it does not follow MATLAB. `Car` has a property `Engine`, inherited or its own:

- In the text of `Car`, a name alone in a role that takes no member, such as `` :mat:class:`Engine` `` and `` :mat:func:`Engine` ``, never finds a member. In MATLAB code the property is `obj.Engine`, so `Engine` alone is never the property. The role finds what it finds in a class without the member: the class `Engine`, of this project or another, or an object of another type, by the lenient rule.
- When nothing has the name, the role is no link, and `-n` warns as for any name that finds nothing. `` :mat:attr:`Engine` `` or `` :mat:class:`Car.Engine` `` links to the property.
- So does a name that `matlab_external_names` has, such as `handle`: in the text of a class with a property `handle`, `` :mat:class:`handle` `` is what it is in a class without the property.
- The rule is for a name alone. `` :mat:class:`pkg.Engine` `` starts with the class `pkg` of this project, so it finds the member of `pkg`, as a path finds a member.
- A type in a field (`:type e: Engine`) follows the same rule.
- `.. mat:autoclass:: Engine` in the content of `Car` keeps what it does: a directive there describes a member of `Car`, so a member that `Car` declares itself gives the warning that the directive cannot document it.

### Directives

| Written                                            | Result, whatever the setting                                                                             |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `.. mat:method:: Boiler.drain`                     | describes it by hand at `/Boiler.m.drain`, and links to `Boiler.drain` go there                          |
| `.. mat:method:: level` in the content of `Boiler` | describes the inherited method without an address and without a warning, since the property has the path |
| `.. mat:automethod:: Boiler.drain`                 | refused with `mat.directive`, which says to write `Tank.drain`                                           |

### Which superclass a member comes from

The rule of PR 30 stays, and gets one more part: **a sealed method wins** over one that is not, wherever its class stands after the `<`. For a class that MATLAB refuses, the first after the `<` is shown.

### Warnings

- `mat.property_and_method` is given only for a property and a method file in one class folder. The inherited pair gives none: MATLAB accepts it without a word.
- A class that MATLAB refuses for its superclasses gives none. MATLAB says so itself, and a wrong guess would accuse valid code.
- The warnings for the names of superclasses (`mat.off_path`, `mat.shadowed`) come with the inherited list too, since it looks them up.

### Speed

The cost must follow the superclass lines, not the names in them.

- The walk of a class's superclasses is made once in a build and its result is kept.
- A line is one object that holds the superclass and the paths of its members. No name in it is written as a role, parsed, or looked up by its text.
- A finished line is used again for every class that has the same one. The synthetic project has 5,617 lines, of which 264 differ.
- In HTML a name is `<a href="…"><code>drain()</code></a>`, without Sphinx's classes, which are most of the bytes. **Not checked:** how that looks in the themes of the docs. Other builders get ordinary links; the prototype had HTML only.
- `PageRecords.note_described` compares each new description with all earlier ones of its page. It needs a set.
- `owned_files.remove_owned` looked at each folder again for every file. PR 32 fixes that.

CPU time and size of the whole site, measured with prototypes on 2026-12-26, one or two runs each:

| Project                                          | No inherited members | Inherited list  | Full descriptions     | Full, with the two fixes |
| ------------------------------------------------ | -------------------- | --------------- | --------------------- | ------------------------ |
| synthetic, 430 classes, 66,848 inherited members | 13.7 s, 11.8 MB      | 16.0 s, 17.6 MB | not finished in 110 s | not finished in 110 s    |
| synthetic, 130 classes, 12,283                   | 3.8 s                | not measured    | 26.8 s                | 20.0 s                   |
| matpower, 547 classes, 17,724                    | 45.6 s, 27.5 MB      | 46.1 s, 29.9 MB | 140.5 s, 92.0 MB      | 96.7 s                   |
| NANSEN, 359 classes, 9,673                       | 17.0 s, 21.6 MB      | 17.4 s, 22.2 MB | 24.9 s, 34.3 MB       | not measured             |

So a name in the list costs about 0.03 ms and 90 bytes, and a full description about 3 ms with the fixes. The docs say so, and advise against full descriptions for a large project.

## PR 30

**Order.** PR 32 merges first: its agent review is closed and it has the fix of `remove_owned`. Then `1.0-rc` is merged into PR 30. A trial merge had four conflicts: ticket 08, `lessons.md`, `domain.md` and `tests/test_html_output.py`.

**Stays:** the choice of the superclass, both members of a pair on the page, the choice by role, and everything that is not about inherited members.

**Goes:**

- [ ] The path with an `@`: `PathReference.declared_by` and the reading of it in `naming`, the maps of `MemberKeys` and the rest in `resolution`, `_inherited_paths`, `_not_inherited`, `_refuse_inherited` and `_described_twin` in `domain`, and the texts that advise it.
- [ ] `Inheritance.warnings`, `_meetings` and `_both` in `objects`.
- [ ] `_INHERITED_OFF` in `documenters` and `domain`, `check_inherited_members` in `class_documenters`, and every other place that asks for the setting before it takes an inherited member as one of the class.

**Is added or changed:**

- [ ] `objects`: a sealed method wins. The comparison with MATLAB on random classes is run again with sealed methods among them, in R2024b and R2026b.
- [ ] `objects`: the result of the walk is kept; the order of the lines.
- [ ] `class_documenters`: the inherited list, its node and its form in each builder; `:inherited-members: Base`.
- [ ] `documenters` and `config`: the option and the setting as above.
- [ ] `domain`: the link to the declaring class, the three directives, the message of the auto directive. A page that shows or looks up an inherited member notes the files of the superclasses, so it is read again when one changes.
- [ ] `page_records`: the set in `note_described`.
- [ ] `data_version` goes up if the stored data changes (decision 27).

**Tests.** What a real project taught is in the smallest class that shows it, not in another real project.

- [ ] In the table `INHERITED` of `tests/test_objects.py`: one row for a sealed method after one that is not. The case of `delete` needs none, since the diamond's `b` has the same rule.
- [ ] One test that a superclass line is one node, and that the superclasses of a class are walked once.
- [ ] CH-CLASS-07 shows the list and the full descriptions; CH-NAMES-13 and the rows for a pair lose the `@`. The tables that name a member in each way get what this spec says with the setting on and off.
- [ ] A generated project in the gauntlet, from a script of about 40 lines: 430 classes in chains up to 6 deep, with 1 to 4 of 30 project mixins each, and `handle` and `matlab.mixin.Copyable`. NANSEN and GUI Layout Toolbox are not added. The gauntlet compares no times: the PR and `test_slow/gauntlet/README.md` give the CPU time, compared by hand.
- [ ] The class pages of all 15 projects change, so there is a new baseline, and the PR explains the difference.

**Docs.**

- [ ] `auto-directives.rst`: the inherited list, the option, the cost, the single member. `configuration.rst`: the setting. `warnings.rst`: `mat.property_and_method` and `mat.directive`. `help-text.rst`: a name finds an inherited member in every project. `directives-and-roles.rst`: the part on a class that inherits both loses its table.
- [ ] `differences-from-matlab.rst` gets two entries: a member of a superclass outside the project is not listed, and where MATLAB would take the member from such a class the page shows the project's; a class that MATLAB refuses for its superclasses is shown.
- [ ] `CHANGES.rst`, and the description of the pull request with its table of what freezes.
- [ ] The specs `objects.md`, `class_documenters.md`, `documenters.md`, `domain.md`, `resolution.md`, `naming.md`, `page_records.md` and `config.md`. These say less or other than the code already at `d767ff34`: `domain.md` on a pair described by hand, `class_documenters.md` and `page_records.md` on which files of superclasses are noted.
- [ ] [matlab-runs.md](matlab-runs.md) becomes a record in `tests/matlab_runs/`.

## Later tickets

Each has a note under its comments.

- **PR 31** (09): its rule "a MATLAB name first" holds for the one advice that is left, `write Tank.drain`. API pages write no new option.
- **PR 32** (10): merges before PR 30. PR 30 adds superclasses to its list "What is read again".
- **PR 35** (13): the page on large projects names full descriptions as a cost.
- **PR 38** (16): the advice `/Cls.m.f` is wrong for a member that has no address of its own; it names the class that declares it.
- **PR 21** (22 of `big-update-try-2`): the option works without a setting, and the warning is for a class folder only.
- **PR 22** (25 of `big-update-try-2`): the comments named below.

## What the PR 30 session found

| Finding                                                                 | Answer                                                                                           |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `See also scale` in `Kid < Par` goes to a path that no page describes   | it links to `/Par.m.scale`. The inherited method is right, not the function: MATLAB links it too |
| the warning for a pair depends on how the class is listed               | no such warning                                                                                  |
| `mat:automethod:: OneSub.rate` has another warning with the setting off | one warning, always                                                                              |
| `:mat:meth:` links to the property when no page describes the method    | it links to the method of the declaring class, or nowhere                                        |
| messages about the `@` path and the setting are incomplete              | neither exists                                                                                   |

## For the maintainer

- The comments on [PR 346](https://github.com/sphinx-contrib/matlabdomain/pull/346) and [issue 180](https://github.com/sphinx-contrib/matlabdomain/issues/180) describe the older design. Both features they promise are there. Out of date: that the option needs the setting, and that names do not find inherited members while it is off.

## Not in 1.0

Each can be added without breaking a link: a value that turns the list off, a way to hide a whole superclass, an address for the second of a pair, an auto directive for one inherited member, a link to a class in between, and a warning for a class that MATLAB refuses.
