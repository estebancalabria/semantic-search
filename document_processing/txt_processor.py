import codecs
from pathlib import Path

from charset_normalizer import from_bytes


class TxtProcessor:
    MINIMUM_FALLBACK_CHAOS = 0.2
    FALLBACK_ENCODING_PREFIXES = (
        "cp125",
        "cp437",
        "cp850",
        "cp852",
        "iso8859",
        "latin",
        "mac_latin",
        "mac_roman",
    )

    def extract(self, path: str) -> list[dict[str, object]]:
        data = Path(path).read_bytes()
        return [{"text": self._decode(data)}]

    def _decode(self, data: bytes) -> str:
        if data.startswith(codecs.BOM_UTF8):
            return data.decode("utf-8-sig")
        if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return data.decode("utf-16")

        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            matches = from_bytes(data)
            if not matches:
                raise UnicodeError("Unable to detect the text encoding reliably")

            best = matches.best()
            if best is None or best.encoding is None:
                raise UnicodeError("Unable to detect the text encoding reliably")
            if best.chaos >= self.MINIMUM_FALLBACK_CHAOS:
                raise UnicodeError("The detected text encoding is ambiguous")
            normalized_encoding = best.encoding.lower().replace("-", "_")
            if not normalized_encoding.startswith(self.FALLBACK_ENCODING_PREFIXES):
                raise UnicodeError("The detected text encoding is ambiguous")

            text = str(best)
            try:
                if text.encode(best.encoding) != data:
                    raise UnicodeError("The detected text encoding is not lossless")
            except (LookupError, UnicodeEncodeError) as error:
                raise UnicodeError(
                    "The detected text encoding is not lossless"
                ) from error
            return text
