# MATLAB checks 25 (R2024b and R2026b): two members of one name, enumeration members, superclasses

Run on 2026-12-25 on Linux (`glnxa64`) with [same_name_members.m](same_name_members.m), which writes the classes:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both gave the same results. Some messages of section 1 are shorter in R2024b, without "in the '...' class". Every class has two members named `level`; they are public.

## 1. two members in one `classdef`

Every pair of a property, a constant property, an event, an enumeration member, a method and a static method, 21 in all, is refused. Three of the messages:

```
One_property_enumeration     -> ERROR 'level' is already defined as a property in the 'One_property_enumeration' class.
One_event_method             -> ERROR 'level' is already defined as an event in the 'One_event_method' class.
One_enumeration_method       -> ERROR 'level' cannot be used for both a method and a member of the 'One_enumeration_method' enumeration class.
```

## 2. a member and a method file, `@C/level.m`

```
File_property                -> property and method
File_constant                -> property and method
File_event                   -> ERROR The name 'level' is used as both a method and an event within the same class definition. Such names must be unique.
File_enumeration             -> ERROR 'level' cannot be used for both a method and a member of the 'File_enumeration' enumeration class.
```

## 3. an inherited member and one of the class's own

| Inherited                     | Own: property, constant | Own: event | Own: enumeration member | Own: method, static method |
| ----------------------------- | ----------------------- | ---------- | ----------------------- | -------------------------- |
| property or constant property | refused                 | refused    | refused                 | property and method        |
| event                         | refused                 | refused    | refused                 | refused                    |
| method or static method       | property and method     | refused    | refused                 | method, its own            |

That is 12 of the 30 pairs accepted and 18 refused. An enumeration member is never inherited, see section 4.

## 4. an enumeration member

`Shade` has the enumeration members `red` and `blue` and the constant property `Best`; `Darker` names `Shade` as its superclass:

```
class(Shade.red)       -> Shade
isprop(Shade.red, ..)  -> 0
PropertyList           -> Best
EnumerationMemberList  -> red, blue
Darker                 -> ERROR 'Darker' cannot subclass 'Shade' because 'Shade' is an enumeration class.
```

## 5. the superclasses of a class

`Bottom < Middle`, `Middle < Top` and `Top < handle`:

```
superclasses('Bottom') -> Middle, Top, handle
SuperclassList         -> Middle
```

## Results

- A property and a method are the only two members of one name that a class can have: with a method file, or when one of them is inherited. An event and an enumeration member never share a name. So a role for one of these needs no rule about which member it finds.
- An enumeration member is an instance of its class and no property. The MathWorks pages "Enumeration Class Restrictions" and "Refer to Enumerations" say the same.
- The superclasses of a class are those its `classdef` line names and theirs in turn.
