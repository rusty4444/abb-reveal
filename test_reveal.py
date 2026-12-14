import base64
import gzip
import unittest

from reveal import gunzip_limited, is_gzip_encoded, reveal, safe_target

INNER = (
    '<div class="postTitle"><h2><a href="/abss/example-title/">'
    "Example Title - Author</a></h2></div>"
    '<div class="postContent"><p>Posted: 1 Jan 2024<br>File Size: 1.18 GBs</p></div>'
)


def hidden(inner):
    blob = base64.b64encode(inner.encode()).decode()
    return '<div class="post re-ab" style="display:none;">%s</div>' % blob


class RevealTests(unittest.TestCase):
    def test_decodes_hidden_post_and_keeps_wrapper(self):
        page = "<html><body>%s</body></html>" % hidden(INNER)
        out, count = reveal(page)
        self.assertEqual(count, 1)
        self.assertIn('class="post re-ab"', out)
        self.assertIn("Example Title - Author", out)
        self.assertIn('href="/abss/example-title/"', out)
        self.assertNotIn("display:none", out)
        self.assertNotIn(base64.b64encode(INNER.encode()).decode()[:24], out)

    def test_rewrites_absolute_site_urls(self):
        out, count = reveal('<a href="https://audiobookbay.lu/abss/example/">x</a>')
        self.assertEqual(count, 0)
        self.assertIn('href="/abss/example/"', out)
        self.assertNotIn("audiobookbay.lu", out)

    def test_leaves_other_hosts(self):
        html = '<img src="https://example.com/cover.jpg">'
        out, _count = reveal(html)
        self.assertIn("example.com", out)


class FetchHelperTests(unittest.TestCase):
    def test_gzip_file_download_is_not_decompressed(self):
        blob = gzip.compress(b"archive contents")
        self.assertFalse(is_gzip_encoded("", "application/gzip", blob))
        self.assertFalse(is_gzip_encoded("", "application/x-bittorrent", blob))

    def test_gzip_encoded_page_is_decompressed(self):
        blob = gzip.compress(b"<html></html>")
        self.assertTrue(is_gzip_encoded("gzip", "application/octet-stream", blob))
        self.assertTrue(is_gzip_encoded("", "text/html", blob))
        self.assertEqual(gunzip_limited(blob), b"<html></html>")

    def test_gzip_bomb_is_refused(self):
        blob = gzip.compress(b"\0" * 5_000_000)
        self.assertLess(len(blob), 100_000)
        with self.assertRaises(OverflowError):
            gunzip_limited(blob, limit=1_000_000)

    def test_corrupt_gzip_raises_bad_gzip_file(self):
        with self.assertRaises(gzip.BadGzipFile):
            gunzip_limited(b"\x1f\x8bnot really gzip")

    def test_safe_target_rejects_escapes(self):
        for path in ("http://evil.example/", "//evil.example/x", "/a/../b", "/a\\b", "x"):
            self.assertIsNone(safe_target(path), path)
        self.assertEqual(safe_target("/?s=dune"), "https://audiobookbay.lu/?s=dune")


if __name__ == "__main__":
    unittest.main()
