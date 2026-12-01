PyWBXMLDecoder
==============

A WAP Binary XML (WBXML) Decoder Written in Python

Written by David Shaw (https://github.com/davidpshaw)

Inspired by EAS Inspector for Fiddler
https://easinspectorforfiddler.codeplex.com

Updates
==============
Updated for Python 3 for compatibility with mitmproxy 2.0 and later

This code is included in mitmproxy as its WBXML content view:
https://github.com/mitmproxy/mitmproxy/tree/main/mitmproxy/contrib/wbxml

Description
==============
I was writing an Exchange ActiveSync client and found it very difficult to troubleshoot because the WBXML format is not human-readable.  I found a nice open source plugin for the Fiddler proxy, but because I use a Mac for development, Fiddler wasn't a good option.

I then found a really great open-source proxy at:  http://mitmproxy.org

It was really good and did most of what I needed, but it was written in Python and did not handle WBXML decoding.  

I wrote this code with significant inspiration from the C# code used in Fiddler, and crafted it as a plug-in to the mitmproxy project, where it has since been included. I felt that it was useful code on its own, so I am releasing it separately as well.

If you have any questions or comments, feel free to open an issue on GitHub.

Running the Tests
==============
The tests use only the Python standard library:

    python3 -m unittest -v

`tests/test_samples.py` decodes each file in `wbxml_samples/` and compares the result with the XML in `tests/expected/`. If you change the decoder's output on purpose, regenerate those files and review the diff before committing:

    UPDATE_EXPECTED=1 python3 -m unittest tests.test_samples

To print the decoded XML for every sample:

    python3 -m PyWBXMLDecoder.ASCommandResponse
