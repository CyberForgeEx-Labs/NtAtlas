"""NtAtlas - a structured atlas of curated undocumented Windows API names.

The package turns the original hand-curated ``API.txt`` files into a single
validated catalog and generates documentation, a C header, and export-table
verification snapshots from it.
"""

from .taxonomy import PROJECT_NAME, SCHEMA_VERSION

__all__ = ["PROJECT_NAME", "SCHEMA_VERSION"]
__version__ = "1.0.0"
