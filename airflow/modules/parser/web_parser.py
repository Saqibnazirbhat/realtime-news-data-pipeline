import re
import random
from contextlib import closing

from requests import get
from requests.exceptions import RequestException

from log import log
from parser.random_headers_list import headers_list


@log
class WebParser:
    def __init__(self, website_url, rotate_header=True):
        self.url = website_url
        self._rotate_header = rotate_header

    def get_random_header(self):
        if self._rotate_header:
            return random.choice(headers_list)

    def get_content(self, timeout=30, proxies=None):
        """Fetch the URL, returning raw bytes or ``None`` on failure.

        Network/HTTP failures are expected when scraping through flaky
        proxies, so they are logged and swallowed (returning ``None``) to
        let the caller move on instead of crashing the whole task.
        """
        kwargs = {
            "timeout": timeout,
            "proxies": proxies,
            "headers": self.get_random_header(),
        }
        try:
            with closing(get(self.url, **kwargs)) as response:
                if self.is_good_response(response):
                    return response.content
                self.logger.warning(
                    "Bad response from %s (status=%s)",
                    self.url, getattr(response, "status_code", "n/a"),
                )
                return None
        except RequestException as err:
            self.logger.warning("Request to %s failed: %s", self.url, err)
            return None

    @staticmethod
    def is_good_response(response):
        content_type = response.headers.get("Content-Type")
        return response.status_code == 200 and content_type is not None

    def __str__(self):
        domain = re.sub("(http[s]?://|www.)", "", self.url)
        return f"WebParser of {domain.upper()}"
