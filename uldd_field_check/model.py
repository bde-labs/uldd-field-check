import xml.etree.ElementTree as ET
from typing import Dict, List, NamedTuple, Optional, Tuple

from .rules import MAX_BYTES


class Node(NamedTuple):
    name: str
    text: str
    parent: int
    nth: int


class DoctypeFound(Exception):
    pass


class NoDoctype(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str, system: str) -> None:
        raise DoctypeFound()


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_xml(blob: bytes) -> Tuple[Optional[List[Node]], Optional[str]]:
    """Return (nodes in document order, None) or (None, reason). Names are local names."""
    if len(blob) > MAX_BYTES:
        return None, "input is too large (limit is %d bytes)" % MAX_BYTES
    parser = ET.XMLParser(target=NoDoctype())
    try:
        parser.feed(blob)
        root = parser.close()
    except DoctypeFound:
        return None, "dtd-not-allowed (a DOCTYPE could expand entities)"
    except ET.ParseError:
        return None, "not-well-formed"
    nodes: List[Node] = []
    seen: Dict[str, int] = {}
    stack = [(root, -1)]
    while stack:
        elem, parent = stack.pop()
        name = local_name(elem.tag) if isinstance(elem.tag, str) else ""
        seen[name] = seen.get(name, 0) + 1
        nodes.append(Node(name, elem.text or "", parent, seen[name]))
        here = len(nodes) - 1
        for child in reversed(list(elem)):
            stack.append((child, here))
    return nodes, None


def parse_date(text: str) -> Optional[Tuple[int, int, int]]:
    """Return (year, month, day) for a real date written YYYY-MM-DD, else None."""
    parts = text.split("-")
    if len(parts) != 3 or [len(p) for p in parts] != [4, 2, 2]:
        return None
    if not all(c in "0123456789" for p in parts for c in p):
        return None
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    if year < 1 or month < 1 or month > 12 or day < 1:
        return None
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if day > days[month - 1]:
        return None
    return year, month, day
