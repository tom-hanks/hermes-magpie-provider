"""Agent-side half of the Magpie provider plugin.

The visible work happens in ``dashboard/plugin_api.py`` and
``desktop/plugin.js``. This module only makes the package a complete Hermes
plugin, so the agent half and the desktop half install and enable together.
"""


def register(_ctx) -> None:
    return None
