"""Pre-renderiza o texto estático (inglês) de todas as páginas a partir de assets/i18n/en.json.

Crawlers de IA não executam JavaScript: o que eles leem é o HTML estático. Este script garante
que todo elemento com data-i18n (e todo atributo em data-i18n-attr) traga o valor de en.json,
para o HTML estático nunca divergir do dicionário. Rode na raiz do repositório:

    python tools/prerender.py
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = json.loads((ROOT / "assets/i18n/en.json").read_text(encoding="utf-8"))


def get(path):
    node = DICT
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


TEXT = re.compile(r'(<(?P<tag>[a-zA-Z][\w-]*)\b(?P<attrs>[^>]*?)\sdata-i18n="(?P<key>[^"]+)"(?P<rest>[^>]*)>)(?P<body>[^<]*)(</(?P=tag)>)')
ATTR = re.compile(r'<[^>]*\sdata-i18n-attr="([^"]+)"[^>]*>')


def render(src):
    missing = []

    def text(m):
        value = get(m.group("key"))
        if value is None:
            missing.append(m.group("key"))
            return m.group(0)
        return m.group(1) + html.escape(value, quote=False) + m.group(7)

    out = TEXT.sub(text, src)

    def attrs(m):
        tag = m.group(0)
        for pair in m.group(1).split(","):
            attr, key = (s.strip() for s in pair.split(":"))
            value = get(key)
            if value is None:
                missing.append(key)
                continue
            tag = re.sub(r'(\s%s=")[^"]*(")' % re.escape(attr), lambda mm: mm.group(1) + html.escape(value) + mm.group(2), tag, count=1)
        return tag

    return ATTR.sub(attrs, out), missing


def main():
    changed = []
    for page in sorted(ROOT.glob("*.html")):
        src = page.read_text(encoding="utf-8")
        out, missing = render(src)
        if missing:
            sys.exit(f"{page.name}: chaves sem valor em en.json: {sorted(set(missing))}")
        if out != src:
            page.write_text(out, encoding="utf-8", newline="")
            changed.append(page.name)
    print("pre-renderizadas:", ", ".join(changed) or "nenhuma mudança")


if __name__ == "__main__":
    main()
