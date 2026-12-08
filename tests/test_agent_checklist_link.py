"""With the SDK installed, a coding agent reads the SDK instead of the docs.
The README, the `kardinal` package docstring and the `kardinal.routing`
docstring are what it opens first, so all three link to the docs page that
lists the questions to ask the business whose tours you plan. They link to the
`.md` address, which returns the full page.
"""

from pathlib import Path

import kardinal
import kardinal.routing

CHECKLIST = "https://developers.kardinal.ai/getting-started/agent-modeling-checklist.md"

_ROOT = Path(__file__).resolve().parent.parent


def test_readme_links_to_the_agent_checklist() -> None:
    assert CHECKLIST in (_ROOT / "README.md").read_text()


def test_package_docstring_links_to_the_agent_checklist() -> None:
    assert CHECKLIST in (kardinal.__doc__ or "")


def test_routing_docstring_links_to_the_agent_checklist() -> None:
    assert CHECKLIST in (kardinal.routing.__doc__ or "")
