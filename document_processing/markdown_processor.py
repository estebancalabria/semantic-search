from markdown_it import MarkdownIt

from document_processing.txt_processor import TxtProcessor


class MarkdownProcessor:
    def __init__(self) -> None:
        self._markdown = MarkdownIt("commonmark")
        self._text_processor = TxtProcessor()

    def extract(self, path: str) -> list[dict[str, object]]:
        raw_text = str(self._text_processor.extract(path)[0]["text"])
        tokens = self._markdown.parse(raw_text)
        units: list[dict[str, object]] = []
        section: str | None = None
        lines: list[str] = []
        index = 0

        def append_unit() -> None:
            if not lines and section is None:
                return
            units.append(
                {
                    "text": "\n".join(lines),
                    "section": section,
                }
            )

        while index < len(tokens):
            token = tokens[index]
            if token.type == "heading_open" and index + 1 < len(tokens):
                append_unit()
                heading = self._inline_text(tokens[index + 1])
                section = heading or None
                lines = [heading] if heading else []
                index += 3
                continue

            if token.type == "inline" and token.content:
                if token.map is not None:
                    lines.append(self._inline_text(token))
            elif token.type in {"fence", "code_block"} and token.content:
                lines.append(token.content.rstrip("\n"))
            index += 1

        append_unit()
        return units

    @staticmethod
    def _inline_text(token: object) -> str:
        children = getattr(token, "children", None) or []
        if not children:
            return str(getattr(token, "content", ""))

        parts: list[str] = []
        for child in children:
            if child.type in {"text", "code_inline", "html_entity"}:
                parts.append(child.content)
            elif child.type in {"softbreak", "hardbreak"}:
                parts.append("\n")
            elif child.type == "image":
                parts.append(child.content)
        return "".join(parts)
