"""Terminal output: the engine's answers are Markdown, so in a terminal they are rendered, with bold,
lists and tables drawn, and the facts, sources and searches around them dimmed. Piped or redirected,
or with --plain, the Markdown is printed as it is, for a file or another program to read."""

import sys

try:
    from rich.console import Console
    from rich.markdown import Markdown
except ImportError:  # Without rich, the output is plain.
    Console = None


class Output:
    def __init__(self, plain=False):
        self.pretty = Console is not None and not plain and sys.stdout.isatty()
        self.console = Console(highlight=False) if self.pretty else None
        pretty_err = Console is not None and not plain and sys.stderr.isatty()
        self.errors = Console(stderr=True, highlight=False) if pretty_err else None

    def markdown(self, text):
        """An answer or a briefing, as Markdown."""
        if self.pretty:
            self.console.print(Markdown(text))
        else:
            print(text)

    def label(self, text):
        """A section's name, such as Facts or Sources."""
        if self.pretty:
            self.console.print(f"\n{text}", style="bold", markup=False)
        else:
            print(f"\n{text}")

    def detail(self, text):
        """A line beside the answer: a fact or a source."""
        if self.pretty:
            self.console.print(text, style="dim", markup=False, overflow="ellipsis", no_wrap=True)
        else:
            print(text)

    def speaker(self, name):
        """Who is answering in a chat."""
        if self.pretty:
            self.console.print(f"\n{name} ›", style="bold cyan", markup=False)
        else:
            print(f"\n{name} › ", end="")

    def status(self, text):
        """A search as it runs, on stderr."""
        if self.errors:
            self.errors.print(text, style="dim", markup=False)
        else:
            print(text, file=sys.stderr, flush=True)
