"""
Golden-file tests: decode every captured sample in wbxml_samples/ and compare
the result with the XML stored in tests/expected/.

After an intentional change to the decoder's output, regenerate the expected
files and review the diff before committing:

    UPDATE_EXPECTED=1 python3 -m unittest tests.test_samples
"""
import os
import unittest
import xml.dom.minidom

from PyWBXMLDecoder.ASCommandResponse import ASCommandResponse

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SAMPLES_DIR = os.path.join(PROJECT_DIR, "wbxml_samples")
EXPECTED_DIR = os.path.join(PROJECT_DIR, "tests", "expected")
UPDATE_EXPECTED = os.environ.get("UPDATE_EXPECTED") == "1"

# Root element each sample should decode to.
EXPECTED_ROOTS = {
	"request-120.wbxml": "Ping",
	"response-151.wbxml": "Sync",
	"response-1858.wbxml": "FolderSync",
	"response-277.wbxml": "Sync",
	"response-3786.wbxml": "FolderSync",
	"response-4148.wbxml": "Provision",
	"response-4569.wbxml": "Sync",
	"response-6318.wbxml": "Sync",
	"response-6801.wbxml": "Sync",
	"response-7407.wbxml": "Provision",
	"response-8661.wbxml": "FolderSync",
	"response-884.wbxml": "Sync",
	"response-9104.wbxml": "Sync",
	"response-9542.wbxml": "Provision",
	"response-9777.wbxml": "FolderSync",
}


def sample_files():
	return sorted(f for f in os.listdir(SAMPLES_DIR) if f.endswith(".wbxml"))


def decode_sample(filename):
	with open(os.path.join(SAMPLES_DIR, filename), "rb") as f:
		return ASCommandResponse(f.read()).getXMLString()


def expected_path(filename):
	return os.path.join(EXPECTED_DIR, os.path.splitext(filename)[0] + ".xml")


class TestSamples(unittest.TestCase):

	def test_every_sample_has_an_expected_root(self):
		self.assertEqual(sorted(EXPECTED_ROOTS), sample_files())

	def test_samples_decode_to_well_formed_xml(self):
		for filename in sample_files():
			with self.subTest(sample=filename):
				dom = xml.dom.minidom.parseString(decode_sample(filename))
				self.assertEqual(dom.documentElement.tagName, EXPECTED_ROOTS[filename])

	def test_samples_have_no_unknown_tags(self):
		for filename in sample_files():
			with self.subTest(sample=filename):
				self.assertNotIn("UNKNOWN_TAG", decode_sample(filename))

	def test_samples_match_expected_output(self):
		for filename in sample_files():
			with self.subTest(sample=filename):
				actual = decode_sample(filename)
				path = expected_path(filename)
				if UPDATE_EXPECTED:
					with open(path, "w", encoding="utf-8", newline="\n") as f:
						f.write(actual)
					continue
				self.assertTrue(os.path.exists(path),
					"Missing {0}; run with UPDATE_EXPECTED=1 to create it".format(path))
				with open(path, encoding="utf-8") as f:
					self.assertEqual(actual, f.read())


if __name__ == "__main__":
	unittest.main()
