import re
import unittest
from html.parser import HTMLParser
from pathlib import Path


class _DomNode:
    def __init__(self, tag: str, attrs: dict[str, str], parent: "_DomNode | None") -> None:
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list[_DomNode] = []

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def node_id(self) -> str:
        return self.attrs.get("id", "")


class _MiniDom(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.root = _DomNode("root", {}, None)
        self.cur = self.root
        self.all_nodes: list[_DomNode] = []
        self.stylesheets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = {k: (v or "") for k, v in attrs}
        if tag == "link" and amap.get("rel") == "stylesheet" and amap.get("href"):
            self.stylesheets.append(amap["href"])
        node = _DomNode(tag, amap, self.cur)
        self.cur.children.append(node)
        self.all_nodes.append(node)
        if tag not in {"meta", "link", "br", "hr", "img", "input"}:
            self.cur = node

    def handle_endtag(self, tag: str) -> None:
        node = self.cur
        while node.parent is not None:
            if node.tag == tag:
                self.cur = node.parent
                return
            node = node.parent


def _simple_match(part: str, node: _DomNode) -> bool:
    id_m = re.findall(r"#([\w-]+)", part)
    cls_m = re.findall(r"\.([\w-]+)", part)
    tag_m = re.match(r"^([a-zA-Z][\w-]*)", part)
    if tag_m and node.tag != tag_m.group(1).lower():
        return False
    if id_m and node.node_id() != id_m[0]:
        return False
    return all(c in node.classes() for c in cls_m)


def _specificity(selector: str) -> tuple[int, int, int]:
    ids = len(re.findall(r"#[\w-]+", selector))
    classes = len(re.findall(r"\.[\w-]+", selector))
    tags = sum(1 for p in selector.split() if re.match(r"^[a-zA-Z][\w-]*", p))
    return (ids, classes, tags)


def _matches(selector: str, node: _DomNode) -> bool:
    parts = selector.strip().split()
    if not parts or not _simple_match(parts[-1], node):
        return False
    cur = node.parent
    for part in reversed(parts[:-1]):
        found = False
        while cur is not None:
            if _simple_match(part, cur):
                found = True
                cur = cur.parent
                break
            cur = cur.parent
        if not found:
            return False
    return True


def _parse_rules(css_text: str) -> list[tuple[str, dict[str, str]]]:
    cleaned = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    rules: list[tuple[str, dict[str, str]]] = []
    for sel_raw, body in re.findall(r"([^{}]+)\{([^{}]+)\}", cleaned):
        decls: dict[str, str] = {}
        for item in body.split(";"):
            if ":" in item:
                k, v = item.split(":", 1)
                decls[k.strip().lower()] = v.strip().lower()
        for sel in sel_raw.split(","):
            if sel.strip():
                rules.append((sel.strip(), decls))
    return rules


def _compute_prop_with_key(
    node: _DomNode, prop: str, rules: list[tuple[str, dict[str, str]]]
) -> tuple[tuple[tuple[int, int, int], int] | None, str | None]:
    best_key: tuple[tuple[int, int, int], int] | None = None
    best_val: str | None = None
    for order, (sel, decls) in enumerate(rules):
        if prop in decls and _matches(sel, node):
            key = (_specificity(sel), order)
            if best_key is None or key >= best_key:
                best_key = key
                best_val = decls[prop]
    return best_key, best_val


def _compute_prop(node: _DomNode, prop: str, rules: list[tuple[str, dict[str, str]]]) -> str | None:
    return _compute_prop_with_key(node, prop, rules)[1]


class TestCssCascadeHidden(unittest.TestCase):
    def test_header_slot_cascade_and_no_important(self):
        html = Path("index.html").read_text(encoding="utf-8")
        dom = _MiniDom()
        dom.feed(html)

        all_css_parts: list[str] = []
        rules: list[tuple[str, dict[str, str]]] = []
        for href in dom.stylesheets:
            css_path = Path(href)
            self.assertTrue(css_path.is_file(), f"Missing stylesheet: {href}")
            css_text = css_path.read_text(encoding="utf-8")
            all_css_parts.append(css_text)
            rules.extend(_parse_rules(css_text))

        joined_css = "\n".join(all_css_parts)
        self.assertNotIn("!important", joined_css.lower())

        headers = [n for n in dom.all_nodes if n.tag == "header"]
        self.assertTrue(headers, "Expected a <header> element in index.html")
        header = headers[0]
        self.assertEqual(_compute_prop(header, "display", rules), "flex")
        root_vars: dict[str, str] = {}
        for sel, decls in rules:
            if ":root" in sel:
                for k, v in decls.items():
                    if k.startswith("--"):
                        root_vars[k] = v.strip()

        def _resolve_val(raw: str | None) -> str | None:
            if not raw:
                return raw
            val = raw.strip()
            if val.startswith("var(") and val.endswith(")"):
                var_name = val[4:-1].split(",", 1)[0].strip()
                return root_vars.get(var_name, val)
            return val

        k_short, v_short = _compute_prop_with_key(header, "background", rules)
        k_color, v_color = _compute_prop_with_key(header, "background-color", rules)
        if k_short is not None and (k_color is None or k_short > k_color):
            bg = _resolve_val(v_short)
        else:
            bg = _resolve_val(v_color)
        self.assertEqual(bg, "#0f172a")

        nav_links = [n for n in dom.all_nodes if n.tag == "a" and "nav-child" in n.classes()]
        self.assertTrue(nav_links, "Expected <a class='nav-child'> element")
        self.assertEqual(_compute_prop(nav_links[0], "display", rules), "flex")


if __name__ == "__main__":
    unittest.main()
