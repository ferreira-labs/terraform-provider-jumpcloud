"""Check the relative links of the Markdown files of the repository.

Fails when a relative link points to a missing file, or to a heading the target Markdown file does not have.
Headings and HTML anchors (<a name>, <a id>) are both valid targets. Links with a scheme (https:, mailto:) and
links inside code blocks are not checked. CHANGELOG.md is skipped.
Managed by shr-foundation. Run it as `python3 scripts/check-links.py [repository root]`.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6}\s+(.*)$")
HTML_ANCHOR = re.compile(r"<a\s+(?:name|id)=\"([^\"]+)\"")


def files():
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"],  # noqa: S603,S607
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.split()
        found = [ROOT / n for n in out]
    except (subprocess.CalledProcessError, FileNotFoundError):
        found = list(ROOT.rglob("*.md"))
    return sorted(p for p in found if p.name != "CHANGELOG.md" and p.exists())


def anchor(text):
    text = re.sub(r"[`*_]", "", text.strip().lower())
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def headings(path):
    found, fenced = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced:
            if m := HEADING.match(line):
                found.add(anchor(m.group(1)))
            found.update(HTML_ANCHOR.findall(line))  # <a name="..."> anchors, as terraform-docs writes them
    return found


def main():
    errors, checked = [], files()
    for path in checked:
        fenced = False
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                fenced = not fenced
            if fenced or line.startswith("```"):
                continue
            for target in LINK.findall(line):
                if re.match(r"^[a-z]+:", target):
                    continue
                part, _, frag = target.partition("#")
                frag = frag.replace("\\_", "_")  # Markdown escapes in the fragment (terraform-docs: #input\_name)
                dest = (path.parent / part).resolve() if part else path
                where = f"{path.relative_to(ROOT)}:{no}"
                if not dest.exists():
                    errors.append(f"{where}: broken link {target}")
                elif frag and dest.suffix == ".md" and frag not in headings(dest):
                    errors.append(f"{where}: no heading #{frag} in {dest.relative_to(ROOT)}")
    for e in errors:
        print(f"check-links: {e}", file=sys.stderr)
    print(f"check-links: {len(checked)} file(s), {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
