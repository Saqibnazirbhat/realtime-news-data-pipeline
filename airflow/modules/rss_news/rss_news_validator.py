from exceptions import ValidationError


class NewsValidator:
    def __init__(self, config):
        self._config = config

    def validate_news(self, news):
        """Validate a ``News`` record, raising ``ValidationError`` on failure.

        Uses explicit raises rather than ``assert`` because assertions are
        stripped when Python runs with ``-O``, which would silently disable
        validation in an optimised deployment.
        """
        news = news.as_dict()
        if not self.check_languages(news):
            raise ValidationError("Unsupported language")
        if not self.check_null_values(news):
            raise ValidationError("Record contains null values")
        if not self.check_description_length(news):
            raise ValidationError("Description too short")

    def check_null_values(self, news):
        news_values = list(news.values())
        return all(news_values)

    def check_description_length(self, news):
        description_length = self._config.get("description_length")
        return len(news.get("description")) >= description_length

    def check_languages(self, news):
        languages = self._config.get("languages")
        lang = news.get("language")
        return any(
            filter(lambda x: x == lang, languages)
        )
