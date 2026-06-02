import textwrap
import unittest

from markdown_to_mediawiki import convert_markdown


class ConvertMarkdownTests(unittest.TestCase):
    def test_converts_common_blocks_and_inline_markup(self):
        markdown = textwrap.dedent(
            """\
            # Title

            Some **bold**, *italic*, `code`, and [link](https://example.com).

            - first
              - nested
            1. numbered

            > quoted
            """
        )

        self.assertEqual(
            convert_markdown(markdown),
            textwrap.dedent(
                """\
                = Title =

                Some '''bold''', ''italic'', <code>code</code>, and [https://example.com link].

                * first
                ** nested
                # numbered

                : quoted
                """
            ),
        )

    def test_converts_fenced_code_blocks(self):
        markdown = textwrap.dedent(
            """\
            ```python
            if value < 3:
                print("small")
            ```
            """
        )

        self.assertEqual(
            convert_markdown(markdown),
            textwrap.dedent(
                """\
                <pre>
                if value &lt; 3:
                    print(&quot;small&quot;)
                </pre>
                """
            ),
        )

    def test_converts_pipe_tables(self):
        markdown = textwrap.dedent(
            """\
            | Name | Value |
            | --- | ---: |
            | **A** | [docs](guide.md) |
            """
        )

        self.assertEqual(
            convert_markdown(markdown),
            textwrap.dedent(
                """\
                {| class="wikitable"
                ! Name !! Value
                |-
                | '''A''' || [[guide|docs]]
                |}
                """
            ),
        )

    def test_converts_setext_headings_and_images(self):
        markdown = textwrap.dedent(
            """\
            Overview
            ========

            ![Alt text](images/example.png)
            """
        )

        self.assertEqual(
            convert_markdown(markdown),
            textwrap.dedent(
                """\
                = Overview =

                [[File:example.png|alt=Alt text|Alt text]]
                """
            ),
        )


if __name__ == "__main__":
    unittest.main()
