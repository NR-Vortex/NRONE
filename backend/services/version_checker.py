from packaging.version import InvalidVersion, Version

MINIMUM_PANEL_VERSION = Version("3.0.0")


def is_supported_version(version: str) -> bool:
    if not version:
        return False
    try:
        return Version(version.strip().lstrip("vV")) >= MINIMUM_PANEL_VERSION
    except InvalidVersion:
        return False
