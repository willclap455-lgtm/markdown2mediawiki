#!/usr/bin/env python3
"""Convert a Markdown file to MediaWiki markup.

The converter intentionally uses only the Python standard library so it can be
run directly in small repositories or copied into documentation workflows.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path


ATX_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
BLOCKQUOTE_RE = re.compile(r"^(\s*>+\s?)(.*)$")
BULLET_RE = re.compile(r"^(\s*)([-+*])\s+(.+)$")
NUMBERED_RE = re.compile(r"^(\s*)\d+[.)]\s+(.+)$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")


def _list_level(indent: str) -> int:
    """Map Markdown indentation to a MediaWiki list nesting level."""
    expanded = indent.replace("\t", "    ")
    return max(1, len(expanded) // 2 + 1)


def _is_external_link(target: str) -> bool:
    return bool(re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE))


def _format_link(label: str, target: str) -> str:
    label = convert_inline(label)
    if _is_external_link(target):
        return f"[{target} {label}]"

    page = target[:-3] if target.lower().endswith(".md") else target
    return f"[[{page}|{label}]]"


def _format_image(alt_text: str, target: str) -> str:
    escaped_alt = alt_text.replace("|", " ")
    if _is_external_link(target):
        return f"[{target} {escaped_alt}]" if escaped_alt else target

    filename = Path(target).name
    return f"[[File:{filename}|alt={escaped_alt}|{escaped_alt}]]"


def convert_inline(text: str) -> str:
    """Convert common inline Markdown markup to MediaWiki markup."""
    code_spans: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        code_spans.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\0CODE{len(code_spans) - 1}\0"

    text = CODE_SPAN_RE.sub(stash_code, text)

    text = IMAGE_RE.sub(lambda match: _format_image(match.group(1), match.group(2)), text)
    text = LINK_RE.sub(lambda match: _format_link(match.group(1), match.group(2)), text)
    text = AUTOLINK_RE.sub(lambda match: f"[{match.group(1)}]", text)

    text = re.sub(r"\*\*(.+?)\*\*", r"'''\1'''", text)
    text = re.sub(r"__(.+?)__", r"'''\1'''", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"''\1''", text)
    text = re.sub(r"(?<!\w)_(?!_)(.+?)(?<!_)_(?!\w)", r"''\1''", text)
    text = re.sub(r"~~(.+?)~~", r"<s>\1</s>", text)

    for index, code in enumerate(code_spans):
        text = text.replace(f"\0CODE{index}\0", code)

    return text


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False

    cells = _split_table_row(stripped)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def _split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]

    return [cell.strip() for cell in stripped.split("|")]


def _format_table_row(line: str, header: bool) -> str:
    cell_marker = "!" if header else "|"
    separator = " !! " if header else " || "
    cells = [convert_inline(cell) for cell in _split_table_row(line)]
    return cell_marker + " " + separator.join(cells)


def _convert_table(lines: list[str], start: int) -> tuple[list[str], int]:
    output = [
        '{| class="wikitable"',
        _format_table_row(lines[start], header=True),
    ]

    index = start + 2
    while index < len(lines):
        line = lines[index]
        if "|" not in line or not line.strip():
            break

        output.extend(["|-", _format_table_row(line, header=False)])
        index += 1

    output.append("|}")
    return output, index


def convert_markdown(markdown: str) -> str:
    """Convert Markdown text to MediaWiki text."""
    lines = markdown.splitlines()
    output: list[str] = []
    in_code_block = False
    fence_marker = ""
    index = 0

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)[:3]
            if not in_code_block:
                in_code_block = True
                fence_marker = marker
                output.append("<pre>")
            elif marker == fence_marker:
                in_code_block = False
                fence_marker = ""
                output.append("</pre>")
            else:
                output.append(html.escape(line))
            index += 1
            continue

        if in_code_block:
            output.append(html.escape(line))
            index += 1
            continue

        if index + 1 < len(lines) and _is_table_separator(lines[index + 1]) and "|" in line:
            table_output, index = _convert_table(lines, index)
            output.extend(table_output)
            continue

        if not stripped:
            output.append("")
            index += 1
            continue

        heading_match = ATX_HEADING_RE.match(line)
        if heading_match:
            level = len(heading_match.group(1))
            marker = "=" * level
            output.append(f"{marker} {convert_inline(heading_match.group(2))} {marker}")
            index += 1
            continue

        if index + 1 < len(lines) and re.fullmatch(r"\s*=+\s*", lines[index + 1]):
            output.append(f"= {convert_inline(stripped)} =")
            index += 2
            continue

        if index + 1 < len(lines) and re.fullmatch(r"\s*-+\s*", lines[index + 1]):
            output.append(f"== {convert_inline(stripped)} ==")
            index += 2
            continue

        if re.fullmatch(r"\s*([-*_]\s*){3,}", line):
            output.append("----")
            index += 1
            continue

        bullet_match = BULLET_RE.match(line)
        if bullet_match:
            level = _list_level(bullet_match.group(1))
            output.append(f"{'*' * level} {convert_inline(bullet_match.group(3))}")
            index += 1
            continue

        numbered_match = NUMBERED_RE.match(line)
        if numbered_match:
            level = _list_level(numbered_match.group(1))
            output.append(f"{'#' * level} {convert_inline(numbered_match.group(2))}")
            index += 1
            continue

        blockquote_match = BLOCKQUOTE_RE.match(line)
        if blockquote_match:
            depth = blockquote_match.group(1).count(">")
            output.append(f"{':' * depth} {convert_inline(blockquote_match.group(2))}")
            index += 1
            continue

        output.append(convert_inline(line))
        index += 1

    if in_code_block:
        output.append("</pre>")

    return "\n".join(output) + ("\n" if markdown.endswith("\n") else "")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a Markdown file to MediaWiki markup."
    )
    parser.add_argument("input", type=Path, help="Markdown file to convert")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file. If omitted, converted text is written to stdout.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    try:
        markdown = args.input.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Could not read {args.input}: {exc}", file=sys.stderr)
        return 1

    converted = convert_markdown(markdown)

    if args.output:
        try:
            args.output.write_text(converted, encoding="utf-8")
        except OSError as exc:
            print(f"Could not write {args.output}: {exc}", file=sys.stderr)
            return 1
    else:
        print(converted, end="")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
