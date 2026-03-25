# daytona-proxy-plugin

A monkey-patch plugin that automatically injects system proxy settings into the
[daytona Python SDK](https://github.com/daytonaio/daytona) without any code
changes.

## Problem

`Daytona` and `AsyncDaytona` create a `Configuration(host=api_url)` internally
and there is no public API to pass proxy settings through `DaytonaConfig`.
The underlying `Configuration.proxy` field exists and is honoured by the REST
client (urllib3 / aiohttp), but there is no way to populate it from the SDK
layer.

## Solution

This plugin subclasses `Configuration` to produce `ProxyConfiguration`, which
reads the system proxy during `__init__` and populates `self.proxy`
automatically.  It then replaces `Configuration` everywhere in
`daytona_api_client` and `daytona_api_client_async` so that the next
`from daytona_api_client import Configuration` picks up the patched class.

## Installation

```bash
pip install daytona-proxy-plugin
```

That's it. No code changes are required.

### How automatic activation works

When installed, the package places a `daytona_proxy_plugin.pth` file in
`site-packages`.  Python's `site` module executes every `import …` line
found in `*.pth` files at interpreter startup — before any user code runs.
The `.pth` file contains:

```
import daytona_proxy_plugin
```

which triggers `apply_patches()` automatically.

### Editable installs / environments where .pth auto-loading is unavailable

Add one line at the top of your entry-point script:

```python
import daytona_proxy_plugin  # noqa: F401  — side-effect import, activates proxy patch
```

Or add it to a `sitecustomize.py` in your virtual environment's `site-packages`.

## Proxy detection

Proxy settings are read with `urllib.request.getproxies()`, which checks (in
priority order):

| Source | Variables / location |
|--------|---------------------|
| Environment | `HTTPS_PROXY` / `https_proxy` |
| Environment | `HTTP_PROXY`  / `http_proxy`  |
| Environment | `ALL_PROXY`   / `all_proxy`   |
| macOS | System Preferences → Network → Proxies |
| Windows | Internet Options / Registry |

The first non-empty value found is used.  If no proxy is configured, the patch
is applied as a no-op (the `proxy` field stays `None`).

## Manual usage

```python
from daytona_proxy_plugin import apply_patches

apply_patches()  # idempotent — safe to call multiple times
```

## License

Apache-2.0
