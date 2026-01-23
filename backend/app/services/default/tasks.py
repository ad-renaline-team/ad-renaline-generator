from pathlib import Path
import asyncio
import random

from app.core.celery_app import celery_app
from app.services.llm.service import LLMService
from app.services.layout.service import TextLayoutService
from app.core.logger_config import setup_logger
from app.core.config import settings

logger = setup_logger(__name__, prefix="workflow")

def _normalize_language(value: str | None) -> str:
    if not value:
        return "ru"
    lang = value.strip().lower()
    aliases = {
        "ru": "ru",
        "rus": "ru",
        "russian": "ru",
        "русский": "ru",
        "en": "en",
        "eng": "en",
        "english": "en",
        "английский": "en",
        "de": "de",
        "ger": "de",
        "german": "de",
        "немецкий": "de",
    }
    return aliases.get(lang, lang)


def _prepare_languages(languages: list[str] | None, count: int = 3) -> list[str]:
    if not languages:
        return ["ru"] * count
    normalized = [_normalize_language(lang) for lang in languages]
    if len(normalized) < count:
        normalized.extend([normalized[-1]] * (count - len(normalized)))
    return normalized[:count]


@celery_app.task(bind=True, name="generate_ad_image")
def generate_ad_image(self, prompt: str, style: str, languages: list[str] | None = None, **kwargs):
    # импорт внутри функции, чтобы backend не тянул torch
    from app.services.comfy.orchestrator import GenerationOrchestrator

    job_id = self.request.id

    out_dir = Path("/data/output")
    out_dir.mkdir(parents=True, exist_ok=True)

    # гарантируем выход в /data/output
    kwargs["output_dir"] = str(out_dir)
    kwargs.setdefault("device", "cpu")

    l = LLMService()
    decomposed, _ = asyncio.run(l.decompose(prompt))
    image_prompt = decomposed.image_prompt
    image_negative = decomposed.image_negative
    text_prompt = decomposed.text_prompt or ""
    logger.info(f"Image prompt: {image_prompt}")
    logger.info(f"Negative prompt: {image_negative}")
    logger.info(f"Text prompt: {text_prompt}")

    g = GenerationOrchestrator(comfyui_server="159.195.42.7:8188")
    layout = TextLayoutService(fonts_folder=settings.FONTS_FOLDER)
    target_languages = _prepare_languages(languages)

    if text_prompt.strip():
        copywriter_result, _ = asyncio.run(l.copywrite(text_prompt))
        base_title = copywriter_result.text_title or ""
        base_subtitle = copywriter_result.text_subtitle or ""
        base_body = copywriter_result.text_body or ""
        text_position = copywriter_result.text_position

        translate_langs = {lang for lang in target_languages if lang != "ru"}
        translations = {}
        if translate_langs:
            translator_result = asyncio.run(l.translate(copywriter_result, sorted(translate_langs)))
            translations = {item.language: item for item in translator_result.translations}
    else:
        logger.info("Empty text_prompt; using placeholder copy")
        base_title = "Sample Title"
        base_subtitle = "Sample Subtitle"
        base_body = "Sample body text."
        text_position = "bottom"
        translations = {}

    base_seed = random.randint(0, 2**63 - 1)
    image_paths: list[str] = []

    for idx, lang in enumerate(target_languages, start=1):
        out_path = out_dir / f"{job_id}_{idx}.png"
        res = g.generate(
            params={
                "prompt": image_prompt,
                "negative_prompt": image_negative or "label, text",
                "scenario": style,
            },
            output_prefix=f"{job_id}_{idx}",
            seed=base_seed + idx,
        )

        if not res.get("is_success", False):
            raise RuntimeError(res.error or "generation failed")

        output_images = res.get("output_images") or []
        if not output_images:
            raise RuntimeError("generation failed: no output images")

        img_path = output_images[0]
        if img_path and img_path != str(out_path):
            Path(img_path).replace(out_path)

        if lang == "ru":
            text_title = base_title
            text_subtitle = base_subtitle
            text_body = base_body
        else:
            translated = translations.get(lang)
            text_title = (translated.text_title if translated else None) or base_title
            text_subtitle = (translated.text_subtitle if translated else None) or base_subtitle
            text_body = (translated.text_body if translated else None) or base_body

        try:
            layout.apply_text(
                image_path=str(out_path),
                text_title=text_title,
                text_subtitle=text_subtitle,
                text_body=text_body,
                text_position=text_position,
                output_path=str(out_path),
            )
        except ValueError:
            logger.info("No text returned from copywriter; skipping layout")

        image_paths.append(str(out_path))

    return {"image_path": image_paths[0], "image_paths": image_paths}
