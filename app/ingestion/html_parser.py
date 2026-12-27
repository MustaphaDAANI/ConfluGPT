"""Turn Confluence storage format into (heading, text) sections."""
from bs4 import BeautifulSoup
from bs4.element import CData, NavigableString, Tag

HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
BLOCKS = {"p", "div", "ul", "ol", "table", "tbody", "blockquote", "pre",
          "ac:structured-macro", "ac:rich-text-body", "ac:plain-text-body",
          "ac:layout", "ac:layout-section", "ac:layout-cell", "ac:task-list", "ac:task"}
# Macro settings and generated elements carry no useful knowledge.
SKIP = {"ac:parameter", "ac:task-id", "ac:task-status", "script", "style"}


def parse_sections(html: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(html or "", "html.parser")
    sections: list[tuple[str, str]] = []
    headings: dict[int, str] = {}
    buffer: list[str] = []

    def flush():
        lines = (line.strip() for line in "".join(buffer).split("\n"))
        text = "\n".join(line for line in lines if line)
        if text:
            path = " > ".join(headings[level] for level in sorted(headings))
            sections.append((path, text))
        buffer.clear()

    def walk(node):
        for child in node.children:
            if isinstance(child, Tag):
                name = child.name
                if name in SKIP:
                    continue
                if name in HEADINGS:
                    flush()
                    level = int(name[1])
                    for old in [k for k in headings if k >= level]:
                        del headings[old]
                    headings[level] = child.get_text(" ", strip=True)
                elif name == "tr":
                    cells = child.find_all(["td", "th"], recursive=False)
                    buffer.append("\n" + " | ".join(c.get_text(" ", strip=True) for c in cells) + "\n")
                elif name == "li":
                    buffer.append("\n- ")
                    walk(child)
                    buffer.append("\n")
                elif name == "br":
                    buffer.append("\n")
                else:
                    walk(child)
                    if name in BLOCKS:
                        buffer.append("\n")
            # Exact types: this keeps text and code (CDATA) but drops comments.
            elif type(child) in (NavigableString, CData):
                buffer.append(str(child))

    walk(soup)
    flush()
    return sections