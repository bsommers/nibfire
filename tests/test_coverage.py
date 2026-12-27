"""Language profiles measure exact source mappings."""

import json
from string import ascii_letters
from tempfile import TemporaryDirectory
from unittest import TestCase

from nibfire import ForgeError, Workspace
from nibfire.coverage import languages, report


class CoverageTests(TestCase):
    def test_profiles_are_explicit_and_samples_use_their_letters(self):
        self.assertEqual(languages(), ["de", "en", "es", "fr", "it", "pt"])
        for language in languages():
            with self.subTest(language=language):
                empty = report([], language)
                letters = empty["missing_characters"]
                self.assertEqual(empty["covered"], 0)
                self.assertEqual(len(letters), empty["required"])
                self.assertTrue(set(empty["sample"]) <= set(letters) | {" "})
                full = report(letters + letters, language)
                self.assertTrue(full["complete"])
                self.assertEqual(full["required"], full["covered"])
                self.assertEqual(full["missing"], [])
                self.assertEqual(json.loads(json.dumps(full)), full)

    def test_missing_exact_scalars(self):
        inventory = ascii_letters + "áéíóúüÁÉÍÓÚÜn\u0303"
        result = report(inventory, "es")
        self.assertFalse(result["complete"])
        self.assertEqual(result["required"], 66)
        self.assertEqual(result["covered"], 64)
        self.assertEqual(result["missing"], ["U+00D1", "U+00F1"])
        self.assertEqual(result["missing_characters"], ["Ñ", "ñ"])

    def test_unknown_profiles_do_not_fall_back(self):
        for invalid in ("", "zz", "es-ES", None, []):
            with self.assertRaises(ForgeError) as error:
                report([], invalid)
            self.assertEqual(error.exception.code, "INVALID_ARGUMENT")
            self.assertEqual(error.exception.details["available"], languages())

    def test_source_coverage(self):
        with TemporaryDirectory() as directory, Workspace(directory) as workspace:
            pilot = workspace.init("pilot")
            self.assertEqual(report(pilot.coverage, "en")["covered"], 8)
            extended = workspace.init("study", extended=True)
            expected = {"de": "ßẞ", "fr": "ÆæÿŒœŸ", "pt": "ÃÕãõ"}
            for language in languages():
                with self.subTest(language=language):
                    result = report(extended.coverage, language)
                    self.assertEqual(
                        result["missing_characters"], sorted(expected.get(language, ""))
                    )
                    self.assertEqual(result["complete"], language not in expected)
