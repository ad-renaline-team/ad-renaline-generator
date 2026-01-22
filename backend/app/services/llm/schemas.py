import json
import re

from json_repair import repair_json
from pydantic import BaseModel, field_validator


def _try_parse_json(text: str) -> dict | None:
    """Attempts to parse text as JSON with repair.

    Args:
        text: Text to parse.

    Returns:
        Parsed dict or None if parsing failed.
    """
    try:
        repaired = repair_json(text)
        result = json.loads(repaired) if isinstance(repaired, str) else repaired
        return result if isinstance(result, dict) else None
    except (json.JSONDecodeError, ValueError):
        return None


def _clean_llm_output(value: str | None) -> str | None:
    """Cleans LLM output from common generation artifacts.

    Handles escape sequences, JSON fragments, trailing punctuation,
    and multiple spaces.

    Args:
        value: Raw string from LLM output.

    Returns:
        Cleaned string or None if empty/invalid.
    """
    if not isinstance(value, str):
        return None

    escapes = str.maketrans({"\\": "", "\n": " ", "\t": " "})

    text = value.translate(escapes)
    text = text.replace('\\"', '"').replace("\\'", "'")

    text = re.sub(r'[\}\]\)]["\'\]]*[^\w\s]*(?=\w)', " ", text, flags=re.UNICODE)
    text = re.sub(r'[\}\{\[\]\(\)"\'\`]+\s*$', "", text)
    text = re.sub(r"^[\W_]+", "", text, flags=re.UNICODE)
    text = re.sub(r"[)}\]\"\'\`_,;:]+([.!?])?$", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = text.strip()

    if not text or not re.search(r"\w", text, re.UNICODE):
        return None

    return text


def _parse_llm_content(content: str) -> dict:
    """Parses LLM content into dict using multiple strategies.

    Tries in order:
    1. Extract and repair JSON object from content
    2. Repair full text as JSON
    3. Extract key: "value" pairs via regex

    Args:
        content: Raw content string from model.

    Returns:
        Parsed dictionary with extracted fields.

    Raises:
        ValueError: If content cannot be parsed by any strategy.
    """
    text = content.strip()
    text = re.sub(r"^```\w*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()

    text = re.sub(r"^\w+\s*\(\s*", "", text)
    text = re.sub(r"\s*\)\s*$", "", text)

    match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
    if match:
        result = _try_parse_json(match.group())
        if result:
            return result

    result = _try_parse_json(text)
    if result:
        return result

    result = {}
    pattern = r'["\']?(\w+)["\']?\s*:\s*"((?:[^"\\]|\\.)*)"'
    for m in re.finditer(pattern, text):
        result[m.group(1)] = m.group(2).replace('\\"', '"')

    if result:
        return result

    raise ValueError(f"Cannot parse content: {text[:200]}")


class DecomposerResult(BaseModel):
    """Validated result from decomposer.

    Attributes:
        image_prompt: English tags for image generation.
        image_negative: English tags for negative prompt.
        text_prompt: Russian product facts for copywriter.
    """

    image_prompt: str | None = None
    image_negative: str | None = None
    text_prompt: str | None = None

    @field_validator("image_prompt", "image_negative", "text_prompt", mode="before")
    @classmethod
    def clean_string(cls, value):
        """Cleans LLM artifacts from string fields.

        Args:
            value: Raw field value from parsed content.

        Returns:
            Cleaned string or None if empty/invalid.
        """
        return _clean_llm_output(value)

    @classmethod
    def from_content(cls, content: str) -> "DecomposerResult":
        """Creates instance from raw LLM content.

        Args:
            content: Raw content string from model.

        Returns:
            Validated DecomposerResult instance.
        """
        return cls(**_parse_llm_content(content))


class CopywriterResult(BaseModel):
    """Validated result from copywriter.

    Attributes:
        text_title: Catchy headline with brand and hook.
        text_subtitle: Customer benefit promise.
        text_body: Facts, prices, CTA.
        text_position: Text placement on banner.
    """

    text_title: str | None = None
    text_subtitle: str | None = None
    text_body: str | None = None
    text_position: str | None = None

    @field_validator(
        "text_title", "text_subtitle", "text_body", "text_position", mode="before"
    )
    @classmethod
    def clean_string(cls, value):
        """Cleans LLM artifacts from string fields.

        Args:
            value: Raw field value from parsed content.

        Returns:
            Cleaned string or None if empty/invalid.
        """
        return _clean_llm_output(value)

    @classmethod
    def from_content(cls, content: str) -> "CopywriterResult":
        """Creates instance from raw LLM content.

        Args:
            content: Raw content string from model.

        Returns:
            Validated CopywriterResult instance.
        """
        return cls(**_parse_llm_content(content))
