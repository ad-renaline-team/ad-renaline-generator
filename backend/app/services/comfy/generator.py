import os
import time
from dataclasses import dataclass
from typing import Optional

import torch
from diffusers import StableDiffusionPipeline

MODEL_ID = "sd-legacy/stable-diffusion-v1-5"

_pipe = None


@dataclass
class GenerationParams:
    """Параметры генерации изображения"""

    prompt: str = "beautiful sunset, texture, high quality, no text"
    negative_prompt: str = "people, face, body, nude, text, letters, watermark, logo, low quality, blurry, noisy, grain"
    steps: int = 25
    guidance_scale: float = 8.0
    width: int = 512
    height: int = 512
    seed: Optional[int] = None
    output_dir: str = "output"


@dataclass
class GenerationResult:
    """Результат генерации изображения"""

    success: bool = False
    image_path: Optional[str] = None
    generation_time: float = 0.0
    prompt: str = ""
    negative_prompt: str = ""
    steps: int = 0
    guidance_scale: float = 0.0
    width: int = 0
    height: int = 0
    seed: Optional[int] = None
    error: Optional[str] = None


def load_model(device: str = "cpu") -> StableDiffusionPipeline:
    """Загрузка и кэширование модели"""
    global _pipe

    if _pipe is None:
        print("Загрузка модели...")
        t_0 = time.time()
        _pipe = StableDiffusionPipeline.from_pretrained(MODEL_ID)
        _pipe = _pipe.to(device)
        print(f"Модель загружена за {time.time() - t_0:.2f} сек")

    return _pipe


def generate_image(
    prompt: str,
    negative_prompt: str = "people, face, body, nude, text, letters, watermark, logo, low quality, blurry, noisy, grain",
    steps: int = 25,
    guidance_scale: float = 8.0,
    width: int = 512,
    height: int = 512,
    seed: Optional[int] = None,
    output_dir: str = "output",
    device: str = "cpu",
) -> GenerationResult:
    # Валидация параметров
    steps = max(15, min(50, steps))
    guidance_scale = max(5.0, min(15.0, guidance_scale))
    width = max(256, min(1024, (width // 8) * 8))
    height = max(256, min(1024, (height // 8) * 8))

    # Создаём результат с параметрами
    result = GenerationResult(
        prompt=prompt,
        negative_prompt=negative_prompt,
        steps=steps,
        guidance_scale=guidance_scale,
        width=width,
        height=height,
    )

    try:
        pipe = load_model(device)

        if not callable(pipe):
            raise RuntimeError("Failed to load pipeline")

        # Создаём генератор и получаем/устанавливаем seed
        generator = torch.Generator(device=device)
        if seed is not None:
            generator.manual_seed(seed)
            result.seed = seed
        else:
            # .seed() задаёт случайный seed и возвращает его
            result.seed = generator.seed()

        pipe.set_progress_bar_config(desc="Генерация изображения")  # ty:ignore[possibly-missing-attribute]

        gen_start = time.time()

        image = pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=steps,
            guidance_scale=guidance_scale,
            width=width,
            height=height,
            generator=generator,
        ).images[0]

        generation_time = time.time() - gen_start

        os.makedirs(output_dir, exist_ok=True)
        safe_filename = (
            prompt[:50].replace(" ", "_").replace("/", "_").replace("\\", "_")
        )
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(output_dir, f"{timestamp}_{safe_filename}.png")

        image.save(out_path)

        result.success = True
        result.image_path = out_path
        result.generation_time = generation_time

    except Exception as e:
        result.error = str(e)

    return result


def get_user_input() -> GenerationParams:
    """Интерактивное получение параметров от пользователя"""
    print("=== Генератор изображений с Stable Diffusion ===\n")

    prompt = input("Введите промпт (описание изображения): ").strip()
    if not prompt:
        prompt = "beautiful sunset, texture, high quality, no text"
        print(f"Используется промпт по умолчанию: {prompt}")

    negative = input("\nВведите негативный промпт (Enter для пропуска): ").strip()
    if not negative:
        negative = "people, face, body, nude, text, letters, watermark, logo, low quality, blurry, noisy, grain"
        print("Используется негативный промпт по умолчанию")

    try:
        steps = int(
            input("\nКоличество шагов (15-50, по умолчанию 25): ").strip() or "25"
        )
    except ValueError:
        steps = 25

    try:
        guidance = float(
            input("\nGuidance scale (5.0-15.0, по умолчанию 8.0): ").strip() or "8.0"
        )
    except ValueError:
        guidance = 8.0

    try:
        width = int(input("\nШирина (по умолчанию 512): ").strip() or "512")
    except ValueError:
        width = 512

    try:
        height = int(input("Высота (по умолчанию 512): ").strip() or "512")
    except ValueError:
        height = 512

    try:
        seed_input = input("\nSeed (Enter для случайного): ").strip()
        seed = int(seed_input) if seed_input else None
    except ValueError:
        seed = None

    return GenerationParams(
        prompt=prompt,
        negative_prompt=negative,
        steps=steps,
        guidance_scale=guidance,
        width=width,
        height=height,
        seed=seed,
    )


def main():
    """Точка входа для интерактивного тестирования"""
    params = get_user_input()

    print("\n" + "=" * 50)
    print("ПАРАМЕТРЫ ГЕНЕРАЦИИ:")
    print(f"Промпт: {params.prompt}")
    print(f"Негативный промпт:  {params.negative_prompt}")
    print(f"Шаги: {params.steps}")
    print(f"Guidance scale: {params.guidance_scale}")
    print(f"Размер: {params.width}x{params.height}")
    print(f"Seed: {params.seed if params.seed else 'случайный'}")
    print("=" * 50 + "\n")

    result = generate_image(
        prompt=params.prompt,
        negative_prompt=params.negative_prompt,
        steps=params.steps,
        guidance_scale=params.guidance_scale,
        width=params.width,
        height=params.height,
        seed=params.seed,
        output_dir=params.output_dir,
    )

    if result.success:
        print(f"\n✓ Изображение сохранено:  {result.image_path}")
        print(f"✓ Время генерации: {result.generation_time:.2f} секунд")
        print(f"✓ Использованный seed: {result.seed}")  # Теперь всегда показываем seed!
    else:
        print(f"\n✗ Ошибка: {result.error}")


if __name__ == "__main__":
    main()
