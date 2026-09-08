"""Vexadyne SysView version information. History in doc/CHANGELOG.md.

``__version__`` tracks the upstream TRCC Linux release this fork is based on, so
it stays directly comparable when merging.  ``__product__`` is the fork's own
identity — one constant, so renaming never means hunting literals through the
tree again.
"""

__product__ = "Vexadyne SysView"
__version__ = "9.9.12"
__version_info__ = tuple(int(x) for x in __version__.split("."))
