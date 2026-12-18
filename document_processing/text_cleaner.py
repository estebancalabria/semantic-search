import re
import unicodedata


class TextCleaner:
    APPROVED_REPAIRS = {
        ("auto", "matización"): "automatización",
    }
    HYPHENATED_LINE = re.compile(
        r"(?P<left>[^\W\d_]+)-\r?\n(?P<right>[^\W\d_]+)",
        re.UNICODE,
    )

    def clean(self, text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("text must be a string")

        cleaned = self._remove_control_characters(text)
        cleaned = self._normalize_unicode(cleaned)
        cleaned = self._fix_hyphenation(cleaned)
        return self._normalize_whitespace(cleaned)

    def _normalize_unicode(self, text: str) -> str:
        return unicodedata.normalize("NFC", text)

    def _normalize_whitespace(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
        normalized = "\n".join(lines)
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
        return normalized.strip()

    def _remove_control_characters(self, text: str) -> str:
        return "".join(
            character
            for character in text
            if character in {"\n", "\r", "\t"}
            or unicodedata.category(character) not in {"Cc", "Cf", "Cs"}
        )

    def _fix_hyphenation(self, text: str) -> str:
        def repair(match: re.Match[str]) -> str:
            left = match.group("left")
            right = match.group("right")
            replacement = self.APPROVED_REPAIRS.get((left, right))
            if replacement is not None:
                return replacement

            candidate = f"{left}{right}"
            surrounding_text = text[: match.start()] + text[match.end() :]
            if candidate in surrounding_text:
                return candidate
            return match.group(0)

        return self.HYPHENATED_LINE.sub(repair, text)
