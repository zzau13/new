"""Find a topic or read one Markdown section. Never execute experiment commands."""
import argparse
from functools import lru_cache
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
INDEXES = (ROOT / "docs/routes", ROOT / "experiments/index")
LINK = re.compile(r"\[[^]]+\]\(([^)#]+)(?:#([^)]+))?\)")


def load_routes():
    """Each index has one table. Its column names are the CLI fields."""
    modules, topics = {}, {}
    for folder in INDEXES:
        for path in sorted(folder.glob("*.md")):
            if path.name == "README.md":
                continue
            rows = [line.strip("|").split("|") for line in path.read_text(encoding="utf-8").splitlines()
                    if line.startswith("|")]
            if len(rows) < 3 or path.stem in modules or path.stem == "sources":
                raise ValueError(f"{path}: expected a unique module with a route table")
            fields = [cell.strip().lower() for cell in rows[0]]
            if fields[:2] != ["topic", "scope"] or len(fields) != len(set(fields)):
                raise ValueError(f"{path}: expected distinct columns starting with Topic and Scope")
            if len(rows[1]) != len(fields) or not all(
                re.fullmatch(r":?-{3,}:?", c.strip()) for c in rows[1]
            ):
                raise ValueError(f"{path}: malformed table separator")
            modules[path.stem] = []
            for cells in rows[2:]:
                if len(cells) != len(fields) or not all(cell.strip() for cell in cells):
                    raise ValueError(f"{path}: incomplete row {cells}")
                row = dict(zip(fields, (cell.strip() for cell in cells)))
                name = row.pop("topic")
                if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name) or name in topics or name == "sources":
                    raise ValueError(f"{path}: invalid or duplicate topic {name}")
                topics[name] = path, row
                modules[path.stem].append(name)
    if not topics or topics.keys() & modules.keys():
        raise ValueError("Missing or ambiguous topic index")
    return modules, topics


@lru_cache(maxsize=None)
def sections(path):
    """Stop at the next heading, including subheadings. Ignore fenced examples."""
    lines = path.read_text(encoding="utf-8").splitlines()
    headings, fenced = {}, False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and re.match(r"^#{1,6} ", line):
            title = line.lstrip("# ").lower()
            slug = re.sub(r"[^\w -]", "", title).replace(" ", "-")
            unique = slug
            suffix = 0
            while unique in headings:
                suffix += 1
                unique = f"{slug}-{suffix}"
            headings[unique] = i
    return lines, headings


def target(index, value, expand=False):
    """Resolve local links relative to the index. Logs and commands stay inert."""
    link = LINK.fullmatch(value)
    if not link:
        if value == "Pending" or (value.startswith("`") and value.endswith("`")):
            return value.strip("`")
        raise ValueError(f"{index}: expected a local link, command or Pending, got {value}")
    path = (index.parent / link[1]).resolve()
    relative = path.relative_to(ROOT).as_posix()
    if not path.is_file():
        raise ValueError(f"{index}: missing {relative}")
    if not link[2]:
        return relative
    if path.suffix != ".md":
        raise ValueError(f"{index}: section requires Markdown: {value}")
    lines, headings = sections(path)
    if link[2] not in headings:
        raise ValueError(f"{index}: missing heading {value}")
    start = headings[link[2]]
    end = next((i for i in headings.values() if i > start), len(lines))
    location = f"{relative}:{start + 1}"
    if not expand:
        return location
    return location + "\n" + "\n".join(lines[start:end]).rstrip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", nargs="?", help="module, topic or sources")
    parser.add_argument("field", nargs="?", help="one field, or a literal source search")
    parser.add_argument("--check", action="store_true", help="validate all indexed targets")
    args = parser.parse_args()
    if args.check and args.topic:
        parser.error("--check takes no topic")
    if args.topic == "sources":
        if not args.field:
            parser.error("supply a term, e.g. sources 1520")
        catalog = ROOT / "docs/agents/sources.md"
        hits = [f"{i} {line}" for i, line in enumerate(catalog.read_text(encoding="utf-8").splitlines(), 1)
                if line.startswith("- ") and args.field.casefold() in line.casefold()]
        if not hits:
            parser.error("no source matches")
        print("\n".join(hits[:6]))
        if len(hits) > 6:
            print(f"{len(hits) - 6} more in docs/agents/sources.md")
        return

    modules, topics = load_routes()
    if args.check:
        for path, row in topics.values():
            for field, value in row.items():
                if field != "scope":
                    target(path, value)
        print(f"Checked {len(topics)} topics in {len(modules)} modules.")
        return
    if not args.topic:
        for module, names in modules.items():
            print(module, *names, sep="  ")
        print("sources  <term>")
        return

    name = args.topic.lower()
    if name not in topics:
        names = modules.get(name) or [key for key, (_, row) in topics.items()
                                      if name in key or name in row["scope"].lower()]
        if not names:
            parser.error("unknown topic, run without arguments to list topics")
        if len(names) != 1:
            for key in names:
                print(key, topics[key][1]["scope"])
            return
        name = names[0]
    index, row = topics[name]
    if args.field:
        field = args.field.lower()
        if field not in row:
            parser.error(f"{name} fields: {', '.join(row)}")
        print(row[field] if field == "scope" else target(index, row[field], expand=True))
    else:
        print(name, row["scope"])
        for field, value in row.items():
            if field != "scope":
                location = target(index, value)
                if value.startswith("["):
                    label = value[1:value.index("]")]
                    print(field, location, f"({label})")
                else:
                    print(field, location)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
