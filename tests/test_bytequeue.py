import unittest

from PyWBXMLDecoder.ASWBXMLByteQueue import ASWBXMLByteQueue
from PyWBXMLDecoder.InvalidDataException import InvalidDataException


class TestByteQueue(unittest.TestCase):

	def test_dequeue_counts_bytes(self):
		q = ASWBXMLByteQueue(b"\x01\x02")
		self.assertEqual(q.bytesEnqueued, 2)
		self.assertEqual(q.dequeueAndLog(), 0x01)
		self.assertEqual(q.dequeueAndLog(), 0x02)
		self.assertEqual(q.bytesDequeued, 2)

	def test_dequeue_empty_raises_instead_of_blocking(self):
		q = ASWBXMLByteQueue(b"")
		with self.assertRaises(InvalidDataException):
			q.dequeueAndLog()

	def test_multibyte_int_single_byte(self):
		self.assertEqual(ASWBXMLByteQueue(b"\x6A").dequeueMultibyteInt(), 0x6A)

	def test_multibyte_int_continuation(self):
		# 0x81 0x20 -> (1 << 7) | 0x20 = 160
		self.assertEqual(ASWBXMLByteQueue(b"\x81\x20").dequeueMultibyteInt(), 160)
		# 0x83 0xFF 0x7F -> (3 << 14) | (0x7F << 7) | 0x7F
		self.assertEqual(ASWBXMLByteQueue(b"\x83\xFF\x7F").dequeueMultibyteInt(), 0xFFFF)

	def test_multibyte_int_leaves_remaining_bytes(self):
		q = ASWBXMLByteQueue(b"\x81\x20\x05")
		q.dequeueMultibyteInt()
		self.assertEqual(q.dequeueAndLog(), 0x05)

	def test_multibyte_int_truncated_raises(self):
		with self.assertRaises(InvalidDataException):
			ASWBXMLByteQueue(b"\x81").dequeueMultibyteInt()

	def test_string_stops_at_null(self):
		q = ASWBXMLByteQueue(b"abc\x00\x01")
		self.assertEqual(q.dequeueString(), "abc")
		self.assertEqual(q.dequeueAndLog(), 0x01)

	def test_string_decodes_utf8(self):
		q = ASWBXMLByteQueue("café 日本".encode("utf-8") + b"\x00")
		self.assertEqual(q.dequeueString(), "café 日本")

	def test_string_invalid_utf8_is_escaped(self):
		self.assertEqual(ASWBXMLByteQueue(b"a\xffb\x00").dequeueString(), "a\\xffb")

	def test_string_missing_terminator_raises(self):
		with self.assertRaises(InvalidDataException):
			ASWBXMLByteQueue(b"abc").dequeueString()

	def test_blob_returns_raw_bytes(self):
		q = ASWBXMLByteQueue(b"\x00\xff\x10\x20")
		self.assertEqual(q.dequeueBlob(3), b"\x00\xff\x10")
		self.assertEqual(q.qsize(), 1)

	def test_blob_truncated_raises(self):
		with self.assertRaises(InvalidDataException):
			ASWBXMLByteQueue(b"\x01\x02").dequeueBlob(5)


if __name__ == "__main__":
	unittest.main()
