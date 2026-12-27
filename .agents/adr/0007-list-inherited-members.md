# List inherited members, and describe them in full only when asked

A class's page lists the members it inherits: one line for each superclass of the project, each name a link to the description on the superclass's page (the **inherited list**). The help text is not repeated. `:inherited-members:` for one class, or `matlab_inherited_members = True` for all, gives each inherited member a **full description** on the subclass's page instead.

A reader of a subclass wants to know what it can do. The list answers that, and one click leads to the text. Repeating the text costs about a hundred times as much for each member: on matpower, a project with 547 classes and 17,700 inherited members, full descriptions turn a site of 28 MB into one of 92 MB and more than double the build.

A property and a method of one name can meet by inheritance, and MATLAB keeps both. With full descriptions both would have the path `/Sub.m.level`. The class's own member has it, else the property. The other one is shown without an address, and links to it go to the class that declares it. There is no path such as `/Sub.m.level@Tank`: addresses freeze at 1.0.0, and this one would serve 23 members in the 15 projects of the gauntlet. It can be added later without breaking a link, and could not be taken back.

## Consequences

- `Sub.run` links to the description of `run` on `Sub`'s page when there is one, else to that of the class that declares it, whatever the settings. MATLAB's `help Sub.run` shows the same text. Another project finds `Sub.run` only when `Sub`'s page describes it: `objects.inv` has described objects only.
- A subclass's page depends on its superclasses, so a change of a superclass reads the pages of its subclasses again.
- A page names a superclass outside the project, such as `handle`, in its "Bases:" line only. The tool does not read that code.
- A name in the list has to stay cheap, since a class with many mixins inherits hundreds. A line is one object that knows its targets. The first prototype wrote every name as a role and looked it up again, and nearly doubled the build of a project with many mixins.

## Considered Options

- **Full descriptions by default**, so that a subclass's page can be read alone. Rejected as the default for its cost, and kept as the option: it is also the only form that describes a member whose superclass no page describes.
- **Nothing but the "Bases:" line.** Rejected: a reader has to visit every superclass to learn what a class can do.
- **`/Sub.m.level@Tank` for the second of a property and a method.** Built in PR 30 and taken out, for the reason above.
