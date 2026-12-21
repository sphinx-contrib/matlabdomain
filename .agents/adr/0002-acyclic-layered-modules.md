# Modules form acyclic layers, in imports and in calls

Modules are arranged in layers, and a module may use only modules in lower layers, so a reader (a person or a model) can understand a module from it and the layers below it alone. This counts every import, including those inside functions and those under `if TYPE_CHECKING:`, and it counts run-time calls: Sphinx enters only through the top layer, where `setup()` connects its event callbacks, and every call goes down a layer. Code does not recurse; loops with an explicit stack and library walkers (`os.walk`) do that work. The layer order is an `import-linter` contract, run in pre-commit and CI, so the graph is checked by a machine and not by convention.

## Considered Options

- **Allow `TYPE_CHECKING` imports upward.** A common Python habit for breaking cycles, rejected: the dependency is still there for the type checker and for the reader, only hidden. A type that a lower module needs moves down to a layer both sides can import.
- **Count only imports that run when the module loads.** Rejected: in an earlier design of 1.0 this view showed no cycles, while imports inside functions and under `TYPE_CHECKING` hid a cycle of five modules.
