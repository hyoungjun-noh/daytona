# Copyright 2025 Daytona Platforms Inc.
# SPDX-License-Identifier: Apache-2.0

"""
Core monkey patching logic for injecting system proxy settings
into daytona API client Configuration classes.
"""

from __future__ import annotations

import importlib
import sys
import urllib.request
from typing import Optional


def _get_system_proxy() -> Optional[str]:
    """
    Read proxy URL from system/environment proxy settings.

    Checks (in priority order):
    1. HTTPS_PROXY / https_proxy  — preferred for Daytona's HTTPS API
    2. HTTP_PROXY  / http_proxy
    3. ALL_PROXY   / all_proxy
    On macOS/Windows, urllib.request.getproxies() also reads OS-level settings
    (System Preferences / Internet Options) in addition to env vars.

    Returns None if no proxy is configured.
    """
    try:
        proxies = urllib.request.getproxies()
        for key in ("https", "http", "all"):
            proxy = proxies.get(key)
            if proxy:
                return proxy
    except Exception:
        pass
    return None


def _make_proxy_configuration(original_cls: type, proxy_url: str) -> type:
    """
    Return a subclass of *original_cls* (a daytona_api_client Configuration)
    that sets ``self.proxy`` to *proxy_url* during ``__init__`` unless the
    caller already provided a value.
    """

    class ProxyConfiguration(original_cls):  # type: ignore[valid-type,misc]
        _daytona_proxy_patched: bool = True

        def __init__(self, *args, **kwargs) -> None:  # type: ignore[override]
            super().__init__(*args, **kwargs)
            # Only inject if the user (or the parent __init__) left proxy unset
            if self.proxy is None:
                self.proxy = proxy_url

    # Preserve the original class identity for introspection / logging
    ProxyConfiguration.__name__ = original_cls.__name__
    ProxyConfiguration.__qualname__ = original_cls.__qualname__
    ProxyConfiguration.__module__ = original_cls.__module__

    return ProxyConfiguration


def _patch_client_package(pkg_name: str) -> None:
    """
    Monkey-patch the ``Configuration`` class inside a daytona API client
    package (*pkg_name* is e.g. ``"daytona_api_client"``).

    The patch replaces ``Configuration`` in:
    - the ``<pkg>.configuration`` sub-module  (definition site)
    - the ``<pkg>`` package namespace          (re-exported by __init__.py)
    - any already-imported sub-modules that cached a direct reference

    This must happen *before* ``daytona._sync.daytona`` (or the async
    counterpart) is imported, because those modules do:

        from daytona_api_client import Configuration

    which binds the name at import time.
    """
    try:
        config_mod = importlib.import_module(f"{pkg_name}.configuration")
        pkg_mod = importlib.import_module(pkg_name)
    except ImportError:
        # Package not installed — skip silently
        return
    except Exception:
        # Never crash the interpreter during site initialisation
        return

    original_cls = getattr(config_mod, "Configuration", None)
    if original_cls is None:
        return

    # Idempotency guard
    if getattr(original_cls, "_daytona_proxy_patched", False):
        return

    proxy_url = _get_system_proxy()
    if not proxy_url:
        return

    patched_cls = _make_proxy_configuration(original_cls, proxy_url)

    # 1. Patch the definition module
    config_mod.Configuration = patched_cls

    # 2. Patch the package-level re-export (set by __init__.py before we run)
    if getattr(pkg_mod, "Configuration", None) is original_cls:
        pkg_mod.Configuration = patched_cls

    # 3. Patch any other sub-modules that already imported Configuration
    #    (e.g. api_client.py may have done `from .configuration import Configuration`)
    for mod_name, mod in list(sys.modules.items()):
        if mod is None:
            continue
        if not mod_name.startswith(pkg_name + "."):
            continue
        if getattr(mod, "Configuration", None) is original_cls:
            mod.Configuration = patched_cls


def apply_patches() -> None:
    """
    Apply proxy patches to all installed daytona API client packages.
    Safe to call multiple times (idempotent).
    """
    _patch_client_package("daytona_api_client")
    _patch_client_package("daytona_api_client_async")
