"""Font attribution for the bundled design, independent of Nibfire's code license."""

from importlib.resources import files

OFL = "OFL-1.1"
LICENSE_URL = "https://openfontlicense.org"
LICENSE_TEXT = files("nibfire").joinpath("OFL.txt").read_bytes()
COPYRIGHT = LICENSE_TEXT.decode().splitlines()[0]


def starter_rights(revision):
    return {
        "creator": "The Mythic Uncial Project Authors",
        "source": "Original Mythic Uncial starter drawings from https://github.com/bsommers/nibfire",
        "permission": "Distributed by the project under the accompanying SIL Open Font License 1.1",
        "license": OFL,
        "revision": revision,
        "notices": COPYRIGHT,
    }
