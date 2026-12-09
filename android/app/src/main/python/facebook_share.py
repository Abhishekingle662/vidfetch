"""Resolve Facebook's public share pages before handing the video to yt-dlp."""

from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.facebook import FacebookIE, FacebookReelIE
from yt_dlp.utils import ExtractorError


class _CanonicalLink(HTMLParser):
    href = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.href = attrs.get("href")


class FacebookShareIE(InfoExtractor):
    _VALID_URL = (
        r'https?://(?:(?:[\w-]+\.)?facebook\.com/share/(?:v|r)/'
        r'|(?:www\.)?fb\.watch/)(?P<id>[\w-]+)'
    )

    def _real_extract(self, url):
        page, response = self._download_webpage_handle(url, self._match_id(url))
        link = _CanonicalLink()
        link.feed(page)
        for candidate in (response.url, self._og_search_url(page, default=None), link.href):
            if not candidate:
                continue
            target = urljoin(response.url, candidate)
            host = urlsplit(target).hostname or ""
            if host != "facebook.com" and not host.endswith(".facebook.com"):
                continue
            for extractor in (FacebookReelIE, FacebookIE):
                if extractor.suitable(target):
                    return self.url_result(target, extractor)
        # Preserve yt-dlp's generic embed detection for other share-page layouts.
        return self.url_result(url, "Generic")


class FacebookPlayerIE(FacebookIE):
    """Try Facebook's public embedded player when the watch page has no media."""

    @classmethod
    def ie_key(cls):
        # Reels and share pages delegate to the built-in extractor by this key.
        return FacebookIE.ie_key()

    def _real_extract(self, url):
        try:
            return super()._real_extract(url)
        except ExtractorError as original:
            video_id = self._match_id(url)
            if not video_id.isdecimal() or not original.msg.startswith("No video found"):
                raise
            if urlsplit(url).path.rstrip("/") == "/video/embed":
                raise
            try:
                return self._extract_from_url(
                    f"https://www.facebook.com/video/embed?video_id={video_id}", video_id
                )
            except ExtractorError:
                raise original from None
