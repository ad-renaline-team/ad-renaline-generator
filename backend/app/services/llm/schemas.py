import re
from pydantic import BaseModel, field_validator


def clean_llm_output(value: str | None) -> str | None:
    """Cleans LLM output from common generation artifacts.

    Handles:
    - Escape sequences (\\n, \\t, \\", etc.)
    - JSON fragments and code garbage
    - Trailing/leading brackets, quotes, punctuation
    - Mid-string JSON errors
    - Multiple spaces

    Args:
        value: Raw string from LLM output.

    Returns:
        Cleaned string or None if empty/invalid.
    """
    if not isinstance(value, str):
        return None

    text = value

    text = text.replace('\\n', ' ')
    text = text.replace('\\t', ' ')
    text = text.replace('\\"', '"')
    text = text.replace("\\'", "'")
    text = text.replace('\\', '')

    text = text.replace('\n', ' ')
    text = text.replace('\t', ' ')

    text = re.sub(r'[\}\]\)]["\'\]]*[^\w\s]*(?=\w)', ' ', text, flags=re.UNICODE)

    text = re.sub(r'[\}\{\[\]\(\)"\'\`]+\s*$', '', text)

    text = text.strip()
    if not text:
        return None

    text = re.sub(r'^[\W_]+', '', text, flags=re.UNICODE)

    garbage = set(')}]\"\'\`_,;:')
    while text:
        if text[-1] in garbage:
            text = text[:-1]
        elif len(text) >= 2 and text[-1] in '.!?' and text[-2] in garbage:
            text = text[:-1]
        else:
            break

    text = re.sub(r',{2,}', ',', text)
    text = re.sub(r'\.[\)\}\]]', '.', text)
    text = re.sub(r',[\)\}\]]', ',', text)

    text = re.sub(r'\s{2,}', ' ', text)

    text = text.strip()

    if not text or not re.search(r'\w', text, re.UNICODE):
        return None

    return text


class DecomposerResult(BaseModel):
    """Validated result from decomposer function call.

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
        """Cleans LLM artifacts from string fields."""
        return clean_llm_output(value)


class CopywriterResult(BaseModel):
    """Validated result from copywriter function call.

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

    @field_validator("text_title", "text_subtitle", "text_body", "text_position", mode="before")
    @classmethod
    def clean_string(cls, value):
        """Cleans LLM artifacts from string fields."""
        return clean_llm_output(value)
