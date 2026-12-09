import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError, unsmuggle_url

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "android/app/src/main/python"))
from facebook_share import FacebookPlayerIE, FacebookShareIE


class FacebookShareTest(unittest.TestCase):
    def test_share_resolution(self):
        share = "https://www.facebook.com/share/v/abc/"
        watch = "https://www.facebook.com/watch/?v=123"
        reel = "https://www.facebook.com/reel/123/"
        cases = [
            (reel, "", reel, "FacebookReel"),
            (share, f'<meta property="og:url" content="{watch}">', watch, "Facebook"),
            (share, '<link rel="canonical" href="/reel/123/">', reel, "FacebookReel"),
            (share, '<link rel="canonical" href="https://example.com/reel/123">', share, "Generic"),
        ]
        with YoutubeDL({"quiet": True}) as ydl:
            extractor = FacebookShareIE(ydl)
            for final_url, page, expected, key in cases:
                with self.subTest(final_url=final_url, page=page), patch.object(
                    extractor, "_download_webpage_handle", return_value=(page, SimpleNamespace(url=final_url))
                ):
                    result = extractor._real_extract(share)
                    self.assertEqual((unsmuggle_url(result["url"])[0], result["ie_key"]), (expected, key))

    def test_missing_video_retries_player_once(self):
        extractor = FacebookPlayerIE()
        with patch.object(extractor, "_extract_from_url", side_effect=[
            ExtractorError("No video found"), {"id": "123"}
        ]) as extract:
            self.assertEqual(extractor._real_extract("https://facebook.com/watch/?v=123"), {"id": "123"})
            self.assertEqual(extract.call_count, 2)
            self.assertEqual(extract.call_args.args, ("https://www.facebook.com/video/embed?video_id=123", "123"))

    def test_login_error_is_preserved(self):
        extractor = FacebookPlayerIE()
        with patch.object(extractor, "_extract_from_url", side_effect=ExtractorError("Login required")) as extract:
            with self.assertRaisesRegex(ExtractorError, "Login required"):
                extractor._real_extract("https://facebook.com/watch/?v=123")
            extract.assert_called_once()

    def test_link_selection(self):
        self.assertTrue(FacebookShareIE.suitable("https://fb.watch/a_b-/"))
        self.assertTrue(FacebookShareIE.suitable("https://m.facebook.com/share/r/example/"))
        self.assertFalse(FacebookShareIE.suitable("https://www.facebook.com/reel/123/"))
        self.assertFalse(FacebookShareIE.suitable("https://facebook.com.example.com/share/v/abc/"))


if __name__ == "__main__":
    unittest.main()
