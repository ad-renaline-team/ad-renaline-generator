from pathlib import Path

from jinja2 import Environment, FileSystemLoader


class PromptManager:
    """Manager for loading and rendering Jinja2 prompt templates.

    Attributes:
        _env: Jinja2 environment instance.
    """

    def __init__(self, templates_dir: Path = Path(__file__).parent / "templates"):
        """Initializes the prompt manager.

        Args:
            templates_dir: Path to templates directory.
        """
        self._env = Environment(
            loader=FileSystemLoader(templates_dir),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def _render(self, template_name: str, **context) -> str:
        """Renders a template with given context.

        Args:
            template_name: Template filename.
            **context: Variables to pass to the template.

        Returns:
            str: Rendered template string.
        """
        template = self._env.get_template(template_name)

        return template.render(**context)

    def get_copywriter_prompt(self, **context) -> str:
        """Generates a copywriter system prompt."""
        return self._render("system_copywriter.jinja2", **context)

    def get_decomposer_prompt(self, **context) -> str:
        """Generates a decomposer system prompt."""
        return self._render("system_decomposer.jinja2", **context)

    def get_translator_prompt(self, **context) -> str:
        """Generates a translator system prompt.

        Args:
            **context: Variables to pass to the template.

        Returns:
            Rendered translator prompt string.
        """
        return self._render("system_translator.jinja2", **context)

    def get_storyboarder_prompt(self, **context) -> str:
        """Generates a storyboarder system prompt.

        Args:
            **context: Variables to pass to the template.

        Returns:
            Rendered storyboarder prompt string.
        """
        return self._render("system_storyboarder.jinja2", **context)
