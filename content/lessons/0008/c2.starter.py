# Lesson 8, challenge 2: extract_html with the standard library's HTMLParser.
import re
from html.parser import HTMLParser

SKIP = {"script", "style", "nav", "header", "footer"}
BLOCKS = {"h1", "h2", "h3", "h4", "p", "li", "td"}


class BlockExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[str] = []  # finished blocks, in page order
        self.parts: list[str] = []   # text pieces of the block being read
        self.skip_depth = 0          # how many skip tags we are inside
        self.block_depth = 0         # how many block tags we are inside

    def flush(self) -> None:
        """End the current block: move its pieces into self.blocks."""
        if self.parts:
            self.blocks.append(" ".join(self.parts))
            self.parts = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        raise NotImplementedError("skip tag: one level deeper. Block tag outside a skip: flush, one level deeper")

    def handle_endtag(self, tag: str) -> None:
        raise NotImplementedError("the mirror image of handle_starttag")

    def handle_data(self, data: str) -> None:
        raise NotImplementedError("keep the stripped text only inside a block and outside every skip tag")


def extract_html(html: str) -> str:
    """Readable text of a page: one block per heading, paragraph, list item or cell."""
    parser = BlockExtractor()
    parser.feed(html)
    parser.close()
    return "\n\n".join(parser.blocks)


def clean_text(text: str) -> str:
    """From challenge 1."""
    text = text.replace("\r\n", "\n").replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
