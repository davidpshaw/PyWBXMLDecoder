"""
Compatibility tests for mitmproxy, which vendors this package as
mitmproxy/contrib/wbxml and uses it from its WBXML content view:

    https://github.com/mitmproxy/mitmproxy/blob/main/mitmproxy/contentviews/_view_wbxml.py

The content view's only entry point is

    ASCommandResponse.ASCommandResponse(data).xmlString

and any exception makes mitmproxy fall back to showing the raw body.

These tests mirror mitmproxy's own test
(test/mitmproxy/contentviews/test__view_wbxml.py) so that the files in
PyWBXMLDecoder/ stay a drop-in replacement for mitmproxy's copy.
"""
import importlib
import os
import shutil
import sys
import tempfile
import unittest

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PACKAGE_DIR = os.path.join(PROJECT_DIR, "PyWBXMLDecoder")
SAMPLES_DIR = os.path.join(PROJECT_DIR, "wbxml_samples")
EXPECTED_DIR = os.path.join(PROJECT_DIR, "tests", "expected")

# A package name that can't collide with the real PyWBXMLDecoder import.
VENDOR_ROOT = "_vendored_mitmproxy"


class TestMitmproxyCompat(unittest.TestCase):

	@classmethod
	def setUpClass(cls):
		# Copy the package to <tmp>/_vendored_mitmproxy/contrib/wbxml/ and import
		# it from there, the same layout mitmproxy uses. This catches any
		# absolute import of PyWBXMLDecoder or dependency on files outside it.
		cls.tmpdir = tempfile.mkdtemp()
		contrib = os.path.join(cls.tmpdir, VENDOR_ROOT, "contrib")
		target = os.path.join(contrib, "wbxml")
		shutil.copytree(PACKAGE_DIR, target, ignore=shutil.ignore_patterns("__pycache__"))
		for pkg in (os.path.join(cls.tmpdir, VENDOR_ROOT), contrib):
			open(os.path.join(pkg, "__init__.py"), "w").close()

		sys.path.insert(0, cls.tmpdir)
		# Same import as mitmproxy/contentviews/_view_wbxml.py
		cls.ASCommandResponse = importlib.import_module(VENDOR_ROOT + ".contrib.wbxml.ASCommandResponse")

	@classmethod
	def tearDownClass(cls):
		sys.path.remove(cls.tmpdir)
		for name in [m for m in sys.modules if m.split(".")[0] == VENDOR_ROOT]:
			del sys.modules[name]
		shutil.rmtree(cls.tmpdir)

	def prettify(self, data):
		# Body of WBXMLContentview.prettify()
		return self.ASCommandResponse.ASCommandResponse(data).xmlString

	def test_header_only_body(self):
		self.assertEqual(self.prettify(b"\x03\x01\x6a\x00"), '<?xml version="1.0" ?>\n')

	def test_garbage_raises(self):
		with self.assertRaises(Exception):
			self.prettify(b"foo")

	def test_mitmproxy_sample(self):
		# mitmproxy's test_wbxml_data/data.wbxml and data-formatted.wbxml are
		# byte-identical copies of these two files.
		with open(os.path.join(SAMPLES_DIR, "response-151.wbxml"), "rb") as f:
			data = f.read()
		with open(os.path.join(EXPECTED_DIR, "response-151.xml"), encoding="utf-8") as f:
			expected = f.read()
		self.assertEqual(self.prettify(data), expected)

	def test_unknown_tag(self):
		# Token 0x3F is not defined in the AirSync code page (0).
		self.assertIn("<UNKNOWN_TAG_3F/>", self.prettify(b"\x03\x01\x6a\x00\x3f"))

	def test_all_samples_render(self):
		# An exception would make mitmproxy fall back to the raw view, so
		# stricter validation must never reject real captured traffic.
		for filename in sorted(os.listdir(SAMPLES_DIR)):
			with self.subTest(sample=filename):
				with open(os.path.join(SAMPLES_DIR, filename), "rb") as f:
					self.assertTrue(self.prettify(f.read()).startswith('<?xml version="1.0" ?>\n<'))


if __name__ == "__main__":
	unittest.main()
