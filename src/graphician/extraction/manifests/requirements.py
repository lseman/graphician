"""Extract graph metadata from PEP 508 strings without resolving dependencies."""

import re

_PREFIX = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[([^\]]*)\])?")


def requirement_parts(requirement: str) -> tuple[str, str | None, str | None]:
    """Read the package prefix before interpreting any version or URL syntax."""
    spec = requirement.partition(";")[0].strip()
    match = _PREFIX.match(spec)
    if not match:
        return "unknown", None, None

    name, extras = match.groups()
    version = spec[match.end():].strip()
    if version.startswith("(") and version.endswith(")"):
        version = version[1:-1].strip()
    if not version.startswith((">", "<", "=", "!", "~")):
        return name, extras, None
    return name, extras, version
