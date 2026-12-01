"""
Decoder tests built from hand-assembled WBXML, covering cases the captured
samples don't exercise (opaque data, UTF-8, unknown tags, malformed input).
"""
import unittest
import xml.dom.minidom

from PyWBXMLDecoder.ASCommandResponse import ASCommandResponse
from PyWBXMLDecoder.ASWBXML import ASWBXML
from PyWBXMLDecoder.GlobalTokens import GlobalTokens
from PyWBXMLDecoder.InvalidDataException import InvalidDataException

# version 1.3, public id 1, charset UTF-8 (0x6A), string table length 0
HEADER = bytes([0x03, 0x01, 0x6A, 0x00])
SWITCH_PAGE = GlobalTokens.SWITCH_PAGE
END = GlobalTokens.END
STR_I = GlobalTokens.STR_I
OPAQUE = GlobalTokens.OPAQUE
CONTENT = 0x40  # "has content" bit on a tag token

# Code page 0 (AirSync) tokens
SYNC, SYNC_KEY, STATUS = 0x05, 0x0B, 0x0E
# Code page 25 (Find) tokens
FIND, SEARCH_ID = 0x05, 0x06


def decode(body):
	decoder = ASWBXML()
	decoder.loadBytes(HEADER + bytes(body))
	return decoder.xmlDoc.documentElement


def text(node):
	return "".join(child.data for child in node.childNodes)


class TestDecoder(unittest.TestCase):

	def test_nested_elements_and_inline_string(self):
		root = decode([SYNC | CONTENT, SYNC_KEY | CONTENT, STR_I, *b"42\x00", END, END])
		self.assertEqual(root.tagName, "Sync")
		self.assertEqual(root.firstChild.tagName, "SyncKey")
		self.assertEqual(text(root.firstChild), "42")

	def test_empty_element(self):
		root = decode([SYNC | CONTENT, STATUS, END])
		self.assertEqual(root.firstChild.tagName, "Status")
		self.assertEqual(root.firstChild.childNodes.length, 0)

	def test_utf8_inline_string(self):
		value = "Grüße 日本"
		root = decode([SYNC | CONTENT, STR_I, *value.encode("utf-8"), 0x00, END])
		self.assertEqual(text(root), value)

	def test_opaque_data_is_hex_cdata(self):
		root = decode([SYNC | CONTENT, OPAQUE, 0x03, 0x00, 0xFF, 0x10, END])
		self.assertEqual(root.firstChild.nodeType, root.CDATA_SECTION_NODE)
		self.assertEqual(root.firstChild.data, "00ff10")

	def test_switch_page(self):
		root = decode([SWITCH_PAGE, 0x0D, 0x05 | CONTENT, END])  # Ping
		self.assertEqual(root.tagName, "Ping")

	def test_find_code_page_is_reachable(self):
		root = decode([SWITCH_PAGE, 25, FIND | CONTENT, SEARCH_ID, END])
		self.assertEqual(root.tagName, "Find")
		self.assertEqual(root.firstChild.tagName, "SearchId")

	def test_code_page_persists_across_tags(self):
		root = decode([SWITCH_PAGE, 25, FIND | CONTENT, SEARCH_ID, SEARCH_ID, END])
		self.assertEqual([n.tagName for n in root.childNodes], ["SearchId", "SearchId"])

	def test_unknown_tag_uses_token_number(self):
		root = decode([SWITCH_PAGE, 25, 0x3F])
		self.assertEqual(root.tagName, "UNKNOWN_TAG_3F")

	def test_header_only_and_unclosed_empty_tag_are_complete(self):
		# Nothing is left open in either case, so neither counts as truncated.
		# (mitmproxy's tests rely on both decoding without an error.)
		self.assertIsNone(decode([]))
		self.assertEqual(decode([0x3F]).tagName, "UNKNOWN_TAG_3F")

	def test_missing_end_names_the_open_element(self):
		with self.assertRaises(InvalidDataException) as ctx:
			decode([SYNC | CONTENT, SYNC_KEY | CONTENT, END])
		self.assertIn("<Sync> was never closed", str(ctx.exception))

	def test_output_is_well_formed_xml(self):
		decoder = ASWBXML()
		decoder.loadBytes(HEADER + bytes([SYNC | CONTENT, STR_I, *b"<&>\x00", END]))
		dom = xml.dom.minidom.parseString(decoder.getXml())
		self.assertEqual(text(dom.documentElement).strip(), "<&>")


class TestMalformedInput(unittest.TestCase):

	def assertInvalid(self, data, message):
		with self.assertRaises(InvalidDataException) as ctx:
			ASWBXML().loadBytes(bytes(data))
		self.assertIn(message, str(ctx.exception))

	def test_non_utf8_charset(self):
		self.assertInvalid([0x03, 0x01, 0x04, 0x00], "only supports UTF-8")

	def test_string_table(self):
		self.assertInvalid([0x03, 0x01, 0x6A, 0x01, 0x00], "string table")

	def test_unknown_code_page_reports_page_id(self):
		self.assertInvalid(HEADER + bytes([SWITCH_PAGE, 99]), "Unknown code page ID 0x63")

	def test_end_out_of_sequence(self):
		self.assertInvalid(HEADER + bytes([END]), "out of sequence")

	def test_tag_with_attributes(self):
		self.assertInvalid(HEADER + bytes([SYNC | 0x80]), "has attributes")

	def test_unsupported_global_token(self):
		self.assertInvalid(HEADER + bytes([GlobalTokens.ENTITY]), "unknown global token")

	def test_truncated_inputs_fail_fast(self):
		# Each of these used to block forever waiting for more bytes.
		cases = {
			"header": [0x03, 0x01],
			"switch page": HEADER + bytes([SWITCH_PAGE]),
			"inline string": HEADER + bytes([SYNC | CONTENT, STR_I, *b"abc"]),
			"opaque length": HEADER + bytes([SYNC | CONTENT, OPAQUE, 0x81]),
			"opaque data": HEADER + bytes([SYNC | CONTENT, OPAQUE, 0x05, 0x01, 0x02]),
			# Cut off cleanly between tokens: everything parses, but the
			# closing END tokens never arrive.
			"missing END": HEADER + bytes([SYNC | CONTENT, SYNC_KEY | CONTENT, STR_I, *b"42\x00", END]),
		}
		for name, data in cases.items():
			with self.subTest(case=name):
				self.assertInvalid(data, "Unexpected end of WBXML data")


class TestASCommandResponse(unittest.TestCase):

	def test_round_trip_accessors(self):
		body = HEADER + bytes([SYNC | CONTENT, STATUS, END])
		response = ASCommandResponse(body)
		self.assertEqual(response.getWBXMLBytes(), body)
		self.assertIn("<Sync>", response.getXMLString())

	def test_empty_body_raises_value_error(self):
		with self.assertRaises(ValueError):
			ASCommandResponse(b"")

	def test_decode_errors_are_wrapped_as_value_error(self):
		with self.assertRaises(ValueError):
			ASCommandResponse(bytes([0x03, 0x01]))


if __name__ == "__main__":
	unittest.main()
