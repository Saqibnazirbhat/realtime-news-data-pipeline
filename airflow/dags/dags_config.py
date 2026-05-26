import os


def _get_int(name, default):
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


class Config:
    """Pipeline configuration.

    Connection-related settings are read from environment variables (with
    sensible Docker-network defaults) so the same code runs unchanged in
    local, staging and production environments. The RSS feed catalogue is
    kept in code because it is domain data, not deployment configuration.
    """

    PROXY_WEBPAGE = os.getenv("PROXY_WEBPAGE", "https://free-proxy-list.net/")

    TESTING_URL = os.getenv("PROXY_TESTING_URL", "https://google.com")

    REDIS_CONFIG = {
        "host": os.getenv("REDIS_HOST", "redis"),
        "port": os.getenv("REDIS_PORT", "6379"),
        "db": _get_int("REDIS_DB", 0),
    }

    REDIS_KEY = os.getenv("REDIS_KEY", "proxies")

    MAX_WORKERS = _get_int("MAX_WORKERS", 50)

    NUMBER_OF_PROXIES = _get_int("NUMBER_OF_PROXIES", 50)

    RSS_FEEDS = {
        "en": [
            "https://www.goal.com/feeds/en/news",
            "https://www.eyefootball.com/football_news.xml",
            "https://www.101greatgoals.com/feed/",
            "https://sportslens.com/feed/",
            "https://deadspin.com/rss"
        ],
        "pl": [
            "https://weszlo.com/feed/",
            "https://sportowefakty.wp.pl/rss.xml",
            "https://futbolnews.pl/feed",
            "https://igol.pl/feed/"
        ],
        "es": [
            "https://as.com/rss/tags/ultimas_noticias.xml",
            "https://e00-marca.uecdn.es/rss/futbol/mas-futbol.xml",
            "https://www.futbolred.com/rss-news/liga-de-espana.xml",
            "https://www.futbolya.com/rss/noticias.xml"
        ],
        "de": [
            "https://www.spox.com/pub/rss/sport-media.xml",
            "https://www.dfb.de/news/rss/feed/"
        ]
    }

    BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092").split(",")

    TOPIC = os.getenv("KAFKA_TOPIC", "rss_news")

    VALIDATOR_CONFIG = {
        "description_length": _get_int("VALIDATOR_DESCRIPTION_LENGTH", 10),
        "languages": [
            "en", "pl", "es", "de"
        ]
    }
