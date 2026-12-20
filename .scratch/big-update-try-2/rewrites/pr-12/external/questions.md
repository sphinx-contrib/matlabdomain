# Reader questions for sphinxcontrib/matlab/external.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `resolvers()` return, how is it wired into a build, and what state does it keep?

Key points:

- (a) It returns a `Resolvers` with three things Sphinx calls: `resolve_missing` and `keep_quiet`, two `missing-reference` callbacks, and `role_resolver`, a `SphinxPostTransform` subclass with `default_priority = 8`, before intersphinx's own resolver of `:external:` roles (9).
- (b) `extension.setup_with` calls `resolvers()` once, connects `resolve_missing` to `missing-reference` with priority 400 (before intersphinx's callback, 500) and `keep_quiet` with priority 900 (after it), and adds `role_resolver` with `app.add_post_transform`.
- (c) The name table of an inventory is made when that inventory is first searched and is kept by that one `Resolvers` result; it is made again when intersphinx holds another inventory under the name. Two `resolvers()` calls share nothing, and nothing is kept in a module-level variable or in the environment.

Source: `sphinxcontrib/matlab/external.py`, `resolvers`, `Resolvers` and `_Tables`; `sphinxcontrib/matlab/extension.py`, `setup_with`; `tests/test_external.py`, `test_the_tables_are_kept_and_made_again_for_another_inventory`; Sphinx's intersphinx, `.venv/lib/python3.15/site-packages/sphinx/ext/intersphinx/_resolve.py`, `IntersphinxRoleResolver.default_priority` (`ReferencesResolver.default_priority - 1`, 9), and `__init__.py`, `setup`, which connects `missing_reference` with Sphinx's default priority, 500.

## Q2. How does an item of an inventory become a row of the name table that a lookup searches?

Key points:

- (a) Only items whose type starts with `mat:` are read. An item whose address is a name address is a chooser item (`output_names.is_name_address` of the address as the other project's `objects.inv` holds it: one that starts with `mat/name/`, once the target URI of `intersphinx_mapping` that intersphinx joined to it is taken off): it is kept by its name and type, and is no row.
- (b) The row's reference is `naming.parse_reference(name, syntax)`, or, when that is `None` (a name of a 0.x project, a file of a file type this project lacks), `naming.written_reference(name, naming.ROOT)`; an item for which that is `None` too, such as `a//b`, is left out with no exception.
- (c) The row's object type is this project's object type of the item's type name (among the file types' object types, `FOLDER` and `NAMESPACE`), or `None`, which only `:mat:obj:` finds. The MATLAB name of a folder is `naming.folder_namespace` of its placement with this project's MATLAB version, so `z/@C/+p/` is no folder of `p`; any other row has the shown name, or the name when the shown name is `-`.

Source: `sphinxcontrib/matlab/external.py`, `_table` and `_reference`; `tests/test_external.py`, `test_a_role_finds_nothing` (`no-reference`, `other-type-own-role`, `other-domain-item`), `test_a_role_finds_an_item_of_a_1_0_inventory` (`other-type-any-role`) and `test_the_folders_of_a_namespace_are_those_matlab_counts`.

## Q3. Which inventories does one reference search, and with what context?

Key points:

- (a) An `:external+lib:` role searches the inventory `lib` alone. Otherwise, when the text before the first `:` is the name of an inventory (`lib:util/scale.m`), only that inventory is searched, with the rest of the text; otherwise every inventory, in the order of their names.
- (b) The context has the role and the object types it accepts (`resolution.role_accepts`) only: no current folder, no current namespace and no current class. A text in the suffix form, such as `.area`, is not looked up.
- (c) Each table is searched with `resolution.resolve`; a `NotFound` is ignored, also its `other`, so a wrong role finds nothing. When a role that accepts `NAMESPACE`, or `:mat:obj:`, found nothing in any inventory, the public folder rows named by the text, as `resolution` cleans it (unquoted, without a final `()`), are taken over all searched inventories: exactly one links, none or several is not found.

Source: `sphinxcontrib/matlab/external.py`, `_resolved` and `_namespace_folder`; `tests/test_external.py`, `test_a_prefix_names_one_inventory_and_is_not_shown`, `test_a_text_before_a_colon_that_is_no_inventory_is_looked_up_whole`, `test_a_namespace_without_a_namespace_object_finds_its_only_folder` and `test_a_role_finds_nothing` (`wrong-role`, `suffix-form`).

## Q4. What happens when a reference finds several objects in other projects?

Key points:

- (a) Candidates with the same address count once, so two inventories of one site give one link and no warning.
- (b) Candidates from more than one inventory give the role's text and a `mat.ambiguous` warning `'<text>' matches several objects: <inventory>:<reference>, ...; write one of them`, with the labels sorted.
- (c) Several in one inventory: with `matlab_link_shadowed_files_to_chooser_pages` true and a chooser item of the shared MATLAB name whose type the role accepts, a link to the chooser item and no warning; otherwise the text and `mat.ambiguous` with the message of `resolution.advice`, whose hint for folders of a namespace that the inventory does not describe is only `use a path reference for one folder`. A quiet lookup (a type in a field) gives no warning: where the warning would come it gets the text, and the chooser link still comes where the setting and a chooser item allow it.

Source: `sphinxcontrib/matlab/external.py`, `_several` and `_resolved`; `tests/test_external.py`, `test_two_inventories_of_one_site_count_once`, `test_several_in_two_inventories_list_each_with_its_inventory`, `test_several_with_a_chooser_item_link_to_it`, `test_several_in_one_inventory_warn_with_the_advice` and `test_a_quiet_lookup_gives_the_text_without_a_warning`.

## Q5. Which references does each of the three handle, and what does each leave alone?

Key points:

- (a) `resolve_missing` handles a node of the `mat` domain that no `:external:` role made; it runs only after the domain returned `None`, so an object of this project always wins and a name that is ambiguous in this project never reaches an inventory.
- (b) `role_resolver` handles each `pending_xref` of the `mat` domain that intersphinx's `:external:` role made; it never asks the domain, so it never finds a local object. A link, or the text after `mat.ambiguous`, replaces the node; a node with no candidate is left to intersphinx's own resolver, which looks the target up as written and, when that finds nothing either, warns `external mat:<role> reference target not found: <target>`.
- (c) `keep_quiet` returns the node's content, so Sphinx gives no warning, for a `mat` node that nothing resolved when the lookup is quiet or when its text, without a final `()`, matches a regular expression of `matlab_external_names` as a whole (`re.fullmatch`); it runs after intersphinx, so a name an inventory has still links. A node of another domain gets `None`.

Source: `sphinxcontrib/matlab/external.py`, `resolvers`; `sphinxcontrib/matlab/domain.py`, `resolve_xref`; Sphinx's `sphinx/ext/intersphinx/_resolve.py`, `IntersphinxRoleResolver.run`; `tests/test_external.py`, `test_resolve_missing_leaves_other_nodes_alone`, `test_keep_quiet_keeps_a_listed_name_and_a_quiet_lookup`, `test_keep_quiet_reads_the_setting_and_leaves_other_domains` and `test_a_build_links_by_role_and_external_role`.
