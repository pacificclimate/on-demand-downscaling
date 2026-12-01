"""Serve every front-end asset from this server instead of third-party CDNs.

Load with ``panel serve ... --plugins panel_app.local_assets_plugin``.

``panel serve`` already serves Bokeh's and Panel's own JS/CSS locally. With
``pn.extension("ipywidgets")`` (needed for the ipyleaflet map and the
ipywidgets controls), the page also pulls in assets from CDNs:

* require.js 2.3.4 from cdnjs. This is hardcoded in
  ``ipywidgets_bokeh.widget.IPyWidget.__javascript__``.
* Font Awesome 4.5.0 CSS from cdnjs. Panel monkeypatches it onto
  ``IPyWidget.__css__`` in ``panel/io/ipywidget.py``.
* Font Awesome 5 CSS from cdn.holoviz.org. ``pn.extension("ipywidgets")``
  adds ``panel.io.resources.CSS_URLS["font-awesome"]`` to ``config.css_files``.
* jupyter-leaflet JS from unpkg.com. ipywidgets_bokeh loads third-party
  widget modules at runtime with ``requirejs`` from
  ``<IPyWidget.cdn>/<module>@<semver>/dist/index.js``, where ``cdn``
  defaults to https://unpkg.com.

None of these is controlled by BOKEH_RESOURCES or Panel's resource mode, so
this plugin changes them at import time, once per server process, before any
session is created:

* require.js is served from the vendored copy in ``panel_app/static/vendor``.
* jupyter-leaflet is served from the AMD build that the ipyleaflet package
  installs under ``share/jupyter/nbextensions``. Its version always matches
  the installed Python package, which an unpkg semver range does not
  guarantee.
* Font Awesome 4.5 is dropped. ipywidgets 8 only needs Font Awesome for the
  ``icon=`` argument, and Font Awesome 5 (``all.css``) also covers the
  v4-style ``fa fa-*`` classes.
* Font Awesome 5 is served from Panel's locally bundled copy.

All URLs are relative, like Panel's own ``static/...`` URLs, so they keep
working when the app is served behind a path prefix.
"""

import logging
import os
import re

from jupyter_core.paths import jupyter_path
from tornado.web import StaticFileHandler

# Must be imported before IPyWidget is patched: importing it sets
# IPyWidget.__css__ to the Font Awesome 4.5 CDN URL.
import panel.io.ipywidget  # noqa: F401
from ipywidgets_bokeh.widget import IPyWidget
from panel.io import resources as pn_resources

log = logging.getLogger(__name__)

URL_PREFIX = "local-assets"
VENDOR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "vendor")
REQUIREJS_FILE = "require-2.3.7.js"

# Third-party ipywidget front-end modules that ipywidgets_bokeh loads via
# requirejs. Any module not listed here gets a 404 instead of falling back to
# a CDN. If you add a widget library, add its nbextension name here.
WIDGET_MODULES = ("jupyter-leaflet",)

REQUIREJS_URL = f"{URL_PREFIX}/vendor/{REQUIREJS_FILE}"
WIDGET_CDN_URL = f"{URL_PREFIX}/widgets"
FONT_AWESOME_URL = (
    f"{pn_resources.LOCAL_DIST}bundled/font-awesome/css/all.min.css"
)


def _find_nbextension(module):
    for base in jupyter_path("nbextensions"):
        candidate = os.path.join(base, module)
        if os.path.isfile(os.path.join(candidate, "index.js")):
            return candidate
    raise RuntimeError(
        f"Cannot serve ipywidget module {module!r} locally: no "
        f"nbextensions/{module}/index.js found in {jupyter_path('nbextensions')}"
    )


def _patch_resources():
    IPyWidget.__javascript__ = [REQUIREJS_URL]
    IPyWidget.__css__ = []
    pn_resources.CSS_URLS["font-awesome"] = FONT_AWESOME_URL

    # IPyWidget.cdn is a per-model Bokeh property. Panel's IPyWidget pane
    # gives no way to set it, so set it as the default on every model.
    original_init = IPyWidget.__init__
    if getattr(original_init, "_local_assets_patched", False):
        return

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("cdn", WIDGET_CDN_URL)
        original_init(self, *args, **kwargs)

    __init__._local_assets_patched = True
    IPyWidget.__init__ = __init__


def _routes():
    routes = [
        (
            rf"/{URL_PREFIX}/vendor/({re.escape(REQUIREJS_FILE)})",
            StaticFileHandler,
            {"path": VENDOR_DIR},
        ),
    ]
    for module in WIDGET_MODULES:
        directory = _find_nbextension(module)
        log.info("Serving ipywidget module %s from %s", module, directory)
        # requirejs asks for <module>@<semver range>/dist/<file>.js. The
        # version segment is ignored; the installed build is always served.
        routes.append(
            (
                rf"/{URL_PREFIX}/widgets/{re.escape(module)}@[^/]+/dist/(.*)",
                StaticFileHandler,
                {"path": directory},
            )
        )
    return routes


_patch_resources()
ROUTES = _routes()
