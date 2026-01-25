from __future__ import annotations

import asyncio
import json
import random
import shutil
from pathlib import Path

from redis.asyncio import Redis

from app.core.config import settings
from app.core.logger_config import setup_logger
from app.services.comfy.orchestrator import GenerationOrchestrator
from app.services.layout.service import TextLayoutService
from app.services.llm.service import LLMService
from app.services.pipeline.dto import GenerateRequest, GenerateResult, PreparedText
from app.services.pipeline.text_preparation import TextPreparationService

logger = setup_logger(__name__, prefix="workflow")


def _prepare_languages(
    languages: list[str] | None, count: int | None = None
) -> list[str]:
    if count is None:
        count = len(languages) if languages else 3
    if not languages:
        return ["ru"] * count
    if len(languages) < count:
        return languages + [languages[-1]] * (count - len(languages))
    return languages[:count]


async def _load_history(uid: str, key_prefix: str) -> list[dict] | None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        raw = await redis.get(f"{key_prefix}:{uid}")
        if raw:
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return None
        return None


async def _save_history(uid: str, key_prefix: str, history: list[dict]) -> None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        await redis.set(f"{key_prefix}:{uid}", json.dumps(history, ensure_ascii=False))


async def _load_base_images(uid: str) -> dict[str, str] | None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        raw = await redis.get(f"base_images:{uid}")
        if raw:
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return None
        return None


async def _save_base_images(uid: str, paths: dict[str, str]) -> None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        await redis.set(f"base_images:{uid}", json.dumps(paths, ensure_ascii=False))


class GenerationService:
    def __init__(
        self,
        llm: LLMService,
        orchestrator: GenerationOrchestrator,
        layout: TextLayoutService,
        out_dir: Path,
    ):
        self.llm = llm
        self.orchestrator = orchestrator
        self.layout = layout
        self.out_dir = out_dir
        self.text_service = TextPreparationService(llm)

    def generate(self, req: GenerateRequest) -> GenerateResult:
        self.out_dir.mkdir(parents=True, exist_ok=True)

        target_languages = _prepare_languages(req.languages, count=req.images_count)
        base_seed = random.randint(0, 2**63 - 1)
        if req.stories_mode:
            return self._generate_stories(req, target_languages, base_seed)
        return self._generate_single(req, target_languages, base_seed)

    def _generate_stories(
        self,
        req: GenerateRequest,
        target_languages: list[str],
        base_seed: int,
    ) -> GenerateResult:
        storyboard = asyncio.run(self.llm.storyboard(req.prompt))
        story_prompts = [item.prompt for item in storyboard.stories if item.prompt]
        if not story_prompts:
            story_prompts = [req.prompt] * req.images_count
        elif len(story_prompts) < req.images_count:
            story_prompts.extend(
                [story_prompts[-1]] * (req.images_count - len(story_prompts))
            )
        else:
            story_prompts = story_prompts[: req.images_count]

        async def _prepare_all():
            max_parallel = max(1, min(3, len(story_prompts)))
            sem = asyncio.Semaphore(max_parallel)

            async def _process(idx: int, story_prompt: str, lang: str):
                async with sem:
                    decomposed, _ = await self.llm.decompose(story_prompt)
                    image_prompt = decomposed.image_prompt
                    image_negative = decomposed.image_negative
                    text_prompt = decomposed.text_prompt or ""
                    prepared = await self.text_service.prepare_async(
                        text_prompt, [lang]
                    )
                    return (
                        idx,
                        story_prompt,
                        lang,
                        image_prompt,
                        image_negative,
                        text_prompt,
                        prepared,
                    )

            tasks = [
                _process(idx, story_prompt, lang)
                for idx, (story_prompt, lang) in enumerate(
                    zip(story_prompts, target_languages), start=1
                )
            ]
            return await asyncio.gather(*tasks)

        prepared_items = asyncio.run(_prepare_all())
        prepared_items.sort(key=lambda item: item[0])

        image_paths: list[str] = []
        for (
            idx,
            story_prompt,
            lang,
            image_prompt,
            image_negative,
            text_prompt,
            prepared,
        ) in prepared_items:
            logger.info(f"Story {idx} prompt: {story_prompt}")
            logger.info(f"Image prompt: {image_prompt}")
            logger.info(f"Negative prompt: {image_negative}")
            logger.info(f"Text prompt: {text_prompt}")

            if not text_prompt.strip():
                logger.info("Empty text_prompt; using placeholder copy")

            out_path = self._render_one(
                req=req,
                idx=idx,
                lang=lang,
                image_prompt=image_prompt,
                image_negative=image_negative,
                prepared=prepared,
                seed=base_seed + idx,
            )
            image_paths.append(str(out_path))

        return GenerateResult(image_paths=image_paths)

    def _generate_single(
        self,
        req: GenerateRequest,
        target_languages: list[str],
        base_seed: int,
    ) -> GenerateResult:
        decomposer_history = None
        if req.uid:
            decomposer_history = asyncio.run(
                _load_history(req.uid, "decomposer_history")
            )

        decomposed, new_decomposer_history = asyncio.run(
            self.llm.decompose(req.prompt, history=decomposer_history)
        )

        if req.uid:
            asyncio.run(
                _save_history(req.uid, "decomposer_history", new_decomposer_history)
            )

        image_prompt = decomposed.image_prompt
        image_negative = decomposed.image_negative
        text_prompt = decomposed.text_prompt

        logger.info(f"Image prompt: {image_prompt}")
        logger.info(f"Negative prompt: {image_negative}")
        logger.info(f"Text prompt: {text_prompt}")

        prepared = asyncio.run(
            self.text_service.prepare_async(text_prompt, target_languages, uid=req.uid)
        )

        if not text_prompt:
            logger.info("Empty text_prompt; using cached or placeholder copy")

        skip_generation = not image_prompt or not image_prompt.strip()
        cached_base_images = None
        if skip_generation and req.uid:
            cached_base_images = asyncio.run(_load_base_images(req.uid))
            if not cached_base_images:
                raise RuntimeError("No image_prompt and no cached base images")

        image_paths: list[str] = []
        new_base_images: dict[str, str] = {}

        for idx, lang in enumerate(target_languages, start=1):
            out_path = self.out_dir / f"{req.output_prefix}_{idx}.png"

            if skip_generation:
                if not cached_base_images:
                    raise RuntimeError(f"Cached base images not found for index {idx}")
                cached_path = cached_base_images.get(str(idx))
                if not cached_path or not Path(cached_path).exists():
                    raise RuntimeError(f"Cached base image not found for index {idx}")
                shutil.copy2(cached_path, out_path)
            else:
                self._generate_image(
                    req=req,
                    idx=idx,
                    out_path=out_path,
                    image_prompt=image_prompt,
                    image_negative=image_negative,
                    seed=base_seed + idx,
                )
                if req.uid:
                    base_path = self._save_base_image(req.uid, idx, out_path)
                    new_base_images[str(idx)] = str(base_path)

            text_title, text_subtitle, text_body = self._select_text(prepared, lang)
            try:
                self.layout.apply_text(
                    image_path=str(out_path),
                    text_title=text_title,
                    text_subtitle=text_subtitle,
                    text_body=text_body,
                    text_position=prepared.text_position,
                    output_path=str(out_path),
                )
            except ValueError:
                logger.info("No text returned from copywriter; skipping layout")

            image_paths.append(str(out_path))

        if new_base_images and req.uid:
            asyncio.run(_save_base_images(req.uid, new_base_images))

        return GenerateResult(image_paths=image_paths)

    def _generate_image(
        self,
        req: GenerateRequest,
        idx: int,
        out_path: Path,
        image_prompt: str,
        image_negative: str | None,
        seed: int,
    ) -> None:
        res = self.orchestrator.generate(
            params={
                "prompt": image_prompt,
                "negative_prompt": image_negative or "label, text",
                "scenario": req.style,
            },
            output_prefix=f"{req.output_prefix}_{idx}",
            seed=seed,
        )

        if not res.get("is_success", False):
            raise RuntimeError(res.get("error") or "generation failed")

        output_images = res.get("output_images") or []
        if not output_images:
            raise RuntimeError("generation failed: no output images")

        img_path = output_images[0]
        if img_path and img_path != str(out_path):
            Path(img_path).replace(out_path)

    def _save_base_image(self, uid: str, idx: int, source_path: Path) -> Path:
        base_dir = settings.BASE_IMAGES_DIR / uid
        base_dir.mkdir(parents=True, exist_ok=True)
        base_path = base_dir / f"{idx}.png"
        shutil.copy2(source_path, base_path)
        return base_path

    def _render_one(
        self,
        req: GenerateRequest,
        idx: int,
        lang: str,
        image_prompt: str | None,
        image_negative: str | None,
        prepared: PreparedText,
        seed: int,
    ) -> Path:
        out_path = self.out_dir / f"{req.output_prefix}_{idx}.png"
        res = self.orchestrator.generate(
            params={
                "prompt": image_prompt,
                "negative_prompt": image_negative or "label, text",
                "scenario": req.style,
            },
            output_prefix=f"{req.output_prefix}_{idx}",
            seed=seed,
        )

        if not res.get("is_success", False):
            raise RuntimeError(res.get("error") or "generation failed")

        output_images = res.get("output_images") or []
        if not output_images:
            raise RuntimeError("generation failed: no output images")

        img_path = output_images[0]
        if img_path and img_path != str(out_path):
            Path(img_path).replace(out_path)

        text_title, text_subtitle, text_body = self._select_text(prepared, lang)
        try:
            self.layout.apply_text(
                image_path=str(out_path),
                text_title=text_title,
                text_subtitle=text_subtitle,
                text_body=text_body,
                text_position=prepared.text_position,
                output_path=str(out_path),
            )
        except ValueError:
            logger.info("No text returned from copywriter; skipping layout")

        return out_path

    @staticmethod
    def _select_text(prepared: PreparedText, lang: str) -> tuple[str, str, str]:
        if lang == "ru":
            return prepared.base_title, prepared.base_subtitle, prepared.base_body
        translated = prepared.translations.get(lang)
        if isinstance(translated, dict):
            text_title = translated.get("text_title") or prepared.base_title
            text_subtitle = translated.get("text_subtitle") or prepared.base_subtitle
            text_body = translated.get("text_body") or prepared.base_body
        else:
            text_title = (
                translated.text_title if translated else None
            ) or prepared.base_title
            text_subtitle = (
                translated.text_subtitle if translated else None
            ) or prepared.base_subtitle
            text_body = (
                translated.text_body if translated else None
            ) or prepared.base_body
        return text_title, text_subtitle, text_body
