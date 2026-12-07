"""Terminal output: the engine's answers are Markdown, so in a terminal they are rendered, with bold,
lists and tables drawn, and the facts, sources and searches around them dimmed. Piped or redirected,
or with --plain, the Markdown is printed as it is, for a file or another program to read."""

import sys

from rich.console import Console
from rich.markdown import Markdown


class Output:
    def __init__(self, plain=False):
        self.console = Console(highlight=False) if not plain and sys.stdout.isatty() else None
        self.errors = Console(stderr=True, highlight=False) if not plain and sys.stderr.isatty() else None

    def markdown(self, text):
        """An answer, as Markdown."""
        if self.console:
            self.console.print(Markdown(text))
        else:
            print(text)

    def label(self, text):
        """A section's name, such as Facts or Sources."""
        if self.console:
            self.console.print(f"\n{text}", style="bold", markup=False)
        else:
            print(f"\n{text}")

    def detail(self, text):
        """A line beside the answer: a fact or a source."""
        if self.console:
            self.console.print(text, style="dim", markup=False, overflow="ellipsis", no_wrap=True)
        else:
            print(text)

    def speaker(self, name):
        """Who is answering in a chat."""
        if self.console:
            self.console.print(f"\n{name} ›", style="bold cyan", markup=False)
        else:
            print(f"\n{name} › ", end="")

    def status(self, text):
        """A search as it runs, on stderr."""
        if self.errors:
            self.errors.print(text, style="dim", markup=False)
        else:
            print(text, file=sys.stderr, flush=True)
