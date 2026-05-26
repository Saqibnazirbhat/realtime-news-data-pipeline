from log import log
from retry import RetryOnException as retry
from exceptions import ValidationError
from proxypool import RedisProxyPoolClient
from rss_news import (
    NewsProducer,
    NewsExporter,
    NewsValidator
)

from airflow.models.baseoperator import BaseOperator
from airflow.utils.decorators import apply_defaults


@log
class RSSNewsOperator(BaseOperator):

    @apply_defaults
    def __init__(
            self,
            validator_config,
            rss_feed,
            language,
            redis_config,
            redis_key,
            bootstrap_servers,
            topic,
            *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.validator_config = validator_config
        self.rss_feed = rss_feed
        self.language = language
        self.redis_config = redis_config
        self.redis_key = redis_key
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic

    @retry(retries=5, delay=2)
    def execute(self, context):
        validator = NewsValidator(self.validator_config)
        producer = NewsProducer(self.rss_feed, self.language)

        # Both clients are used as context managers so the Redis connection
        # and Kafka producer are always closed, even on error.
        with RedisProxyPoolClient(self.redis_key, self.redis_config) as redis, \
                NewsExporter(self.bootstrap_servers) as exporter:
            proxy = redis.get_proxy()
            if proxy is None:
                self.logger.warning(
                    "No proxy available for %s; fetching directly", self.rss_feed
                )
            else:
                self.logger.info("Using proxy %s for %s", proxy, self.rss_feed)

            exported, skipped = 0, 0
            try:
                for news in producer.get_news_stream(proxy):
                    try:
                        validator.validate_news(news)
                    except ValidationError as err:
                        # A single low-quality item should not fail the batch.
                        skipped += 1
                        self.logger.debug("Skipping invalid news: %s", err)
                        continue
                    exporter.export_news_to_broker(self.topic, news.as_dict())
                    exported += 1
            except Exception as err:
                # A fetch/export failure is likely a bad proxy: drop it so the
                # next attempt picks a different one, then bubble up to retry.
                redis.lpop_proxy()
                self.logger.error(
                    "Failed exporting news from %s: %s", self.rss_feed, err
                )
                raise

            self.logger.info(
                "%s: exported %d, skipped %d", self.rss_feed, exported, skipped
            )
