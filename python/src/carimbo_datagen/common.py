"""What the skeleton CLI and the dataset build share, kept light on purpose.

This module has no CLI code and must never import the scan stack (pypdfium2, zxing-cpp,
reportlab) or a module that loads it (``quota``, ``scan``, ``dataset``, ``dataset_spec``), so that
``carimbo-datagen build`` and ``check`` stay free of it (python/tests/test_datagen_imports.py).
"""

from __future__ import annotations

# The master seed of dataset-001. It lives here, not in quota.py, so the CLI can name the dataset
# commands' default without loading the scan stack (D-01).
DATASET_SEED = 20261022
