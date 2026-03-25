# Copyright 2025 Daytona Platforms Inc.
# SPDX-License-Identifier: Apache-2.0

"""
daytona-proxy-plugin
====================
A monkey-patch plugin that injects system proxy settings into the
``daytona_api_client`` and ``daytona_api_client_async`` Configuration classes.

Automatic activation
--------------------
When installed via pip, this package ships a ``daytona_proxy_plugin.pth``
file into ``site-packages``.  Python's ``site`` module processes every
``.pth`` file in ``site-packages`` at interpreter startup; any line that
begins with ``import`` is executed as Python code.  The ``.pth`` file
contains exactly::

    import daytona_proxy_plugin

so this ``__init__.py`` — and therefore :func:`apply_patches` — is called
automatically before any user code runs.

Manual activation (editable installs / alternative environments)
----------------------------------------------------------------
If the automatic mechanism is unavailable, add one line to your entry-point
script or to a ``sitecustomize.py``::

    import daytona_proxy_plugin  # noqa: F401  (side-effect import)

How the patch works
-------------------
``apply_patches()`` subclasses the ``Configuration`` class in each API
client package and replaces the class object in every location where it
is referenced (definition module + package ``__init__`` + any
already-imported sibling modules).  The subclass overrides ``__init__``
to set ``self.proxy`` from the system/environment proxy settings if the
field is still ``None`` after the original ``__init__`` runs.

System proxy detection uses :func:`urllib.request.getproxies`, which
reads (in order of preference):

* ``HTTPS_PROXY`` / ``https_proxy`` environment variable
* ``HTTP_PROXY``  / ``http_proxy``  environment variable
* ``ALL_PROXY``   / ``all_proxy``   environment variable
* macOS System Preferences proxy settings (via ``SystemConfiguration``)
* Windows Internet Options proxy settings (via the registry)
"""

from ._patch import apply_patches

# Run the patch immediately on import so that a bare
#   import daytona_proxy_plugin
# is sufficient — no further call needed by the user.
apply_patches()

__all__ = ["apply_patches"]
