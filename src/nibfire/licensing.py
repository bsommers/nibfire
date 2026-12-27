"""Bundled starter attribution, independent of Nibfire's code license."""

from importlib.resources import files

from .errors import ForgeError

OFL = "OFL-1.1"
LICENSE_URL = "https://openfontlicense.org"
LICENSE_TEXT = files("nibfire").joinpath("OFL.txt").read_bytes()
COPYRIGHT = LICENSE_TEXT.decode().splitlines()[0]


def _starter_name(family):
    from .families import FAMILIES

    if not isinstance(family, str) or family not in FAMILIES:
        raise ForgeError("INVALID_SOURCE", "Unknown starter attribution")
    return FAMILIES[family].name


def copyright_notice(family):
    from .families import DEFAULT

    return COPYRIGHT.replace(_starter_name(DEFAULT), _starter_name(family))


def license_text(family):
    """Keep the complete, shared OFL body and vary only the starter's notice."""
    return copyright_notice(family).encode() + LICENSE_TEXT[len(COPYRIGHT.encode()) :]


def license_for_notice(notice):
    from .families import FAMILIES

    for family in FAMILIES:
        if notice == copyright_notice(family):
            return license_text(family)
    return None


def starter_rights(revision, family="mythic-uncial"):
    name = _starter_name(family)
    return {
        "creator": f"The {name} Project Authors",
        "source": f"Original {name} starter drawings from https://github.com/bsommers/nibfire",
        "permission": "Distributed by the project under the accompanying SIL Open Font License 1.1",
        "license": OFL,
        "revision": revision,
        "notices": copyright_notice(family),
    }
