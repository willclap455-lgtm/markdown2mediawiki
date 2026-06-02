# markdown2mediawiki

A small, dependency-free Python script that converts common Markdown syntax into
MediaWiki markup you can paste into wiki pages.

## Usage

Write converted text to stdout:

```bash
python3 markdown_to_mediawiki.py input.md
```

Write converted text to a file:

```bash
python3 markdown_to_mediawiki.py input.md -o output.wiki
```

## Supported Markdown

The converter handles the Markdown constructs most often needed for wiki pages:

- ATX and Setext headings
- Bold, italic, strikethrough, and inline code
- Inline links and images
- Bulleted and numbered lists, including indentation-based nesting
- Blockquotes
- Fenced code blocks
- Horizontal rules
- GitHub-style pipe tables

Markdown does not map perfectly to MediaWiki, so uncommon extensions may need a
manual pass after conversion.

## Development

Run the tests with:

```bash
python3 -m unittest discover -s tests
```
