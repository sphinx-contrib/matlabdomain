``sphinx-autobuild``, and so ``make livehtml``, builds the pages; it does
not write the :term:`API pages <API page>`. When a file, a folder or a
namespace is added, removed or renamed, run ``scmd apidoc docs`` (``make
apidoc`` in the docs folder): a running ``sphinx-autobuild`` then builds
again with the new pages. When the API pages are written before each build
and not committed, run it before the first ``make livehtml`` too.
