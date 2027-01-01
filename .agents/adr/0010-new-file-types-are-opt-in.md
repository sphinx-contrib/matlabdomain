# A change that alters what a 1.x project sees is opt-in until a major release

A new file type (Simulink's `.slx` and `.mdl`, `.mlx`, `.ssc`) changes what a project on 1.0.0 sees, even with the same `conf.py` and pages. A file that MATLAB runs before a `.m` file shadows it, so roles to the `.m` file become text and its stable address `mat/name/<name>.html` goes. A sidecar doc such as `plant.md` beside `plant.slx` loses its page, and a folder that holds only models becomes a folder object. So a new file type is a breaking change when it lands, even though the deviations page already says such a file can win: a breaking change tells a user to look for breakage. The maintainer still wants a new file type to be a 1.x release ("We want the addition of Simulink to be 1.0 to 1.1 and not 1.0 to 2.0"). So a 1.x release adds a new file type, and any other change that alters what an existing project sees, behind a new `matlab_` **opt-in setting** that is off by default. A new setting is only an addition, and a project sees nothing until it turns the setting on. It expects the change when it does. Only a major release turns such a setting on by default. Removing a deviation follows the same rule: it is a 1.x change only behind an opt-in setting. Decided by the maintainer on 2027-01-01, in [map ticket 17](../../.scratch/1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md).

## Consequences

- No opt-in setting exists in 1.0.0. The first 1.x release that needs one adds it, and that release decides its shape (one list of file types, or one setting each).
- 1.0.0 still prepares for it in three places, because these would change pages later whatever a project turns on. Every extension MATLAB runs by name is refused as a folder name. The API-check JSON keeps its keys and values but may gain keys. The docs say what a 1.x release may change.
- A project that turns a file type on may see `-W` builds, `scmd apidoc --check` and `scmd unlisted-folders` fail until it runs them again. So may a project after any upgrade, because a fix can add a warning.

## Considered Options

- **Each new file type is a major release.** Rejected: Simulink, `.mlx` and `.ssc` would each need a 2.0, and a project without those files would upgrade for nothing.
- **Removing a deviation counts as a fix, so a 1.x release.** Rejected: the deviations page names such files, but the change still removes pages and links a project has, without its asking.
- **Add the opt-in setting in 1.0.0, with no values yet.** Rejected: a new setting can be added in any 1.x release, and its shape is better decided with the first file type that uses it.
