import time
import torch
from pathlib import Path
from diffusers import StableDiffusionPipeline

MODEL_ID = "sd-legacy/stable-diffusion-v1-5"
OUTPUT_DIR = Path("data") / "output"  # ✅ правильно по вашему репо


def get_user_input():
    """Получение параметров от пользователя"""
    print("=== Генератор изображений с Stable Diffusion ===\n")

    prompt = input("Введите промпт (описание изображения): ").strip()
    if not prompt:
        prompt = "beautiful sunset, texture, high quality, no text"
        print(f"Используется промпт по умолчанию: {prompt}")

    negative = input("\nВведите негативный промпт (что НЕ показывать, Enter для пропуска): ").strip()
    if not negative:
        negative = "people, face, body, nude, text, letters, watermark, logo, low quality, blurry, noisy, grain"
        print("Используется негативный промпт по умолчанию")

    try:
        steps = int(input("\nКоличество шагов генерации (15-50, по умолчанию 25): ").strip() or "25")
        steps = max(15, min(50, steps))
    except ValueError:
        steps = 25
        print("Используется 25 шагов")

    try:
        guidance = float(input("\nGuidance scale (5.0-15.0, по умолчанию 8.0): ").strip() or "8.0")
        guidance = max(5.0, min(15.0, guidance))
    except ValueError:
        guidance = 8.0
        print("Используется guidance scale 8.0")

    try:
        width = int(input("\nШирина изображения (по умолчанию 512): ").strip() or "512")
        width = max(256, min(1024, width))
        width = (width // 8) * 8
    except ValueError:
        width = 512

    try:
        height = int(input("Высота изображения (по умолчанию 512): ").strip() or "512")
        height = max(256, min(1024, height))
        height = (height // 8) * 8
    except ValueError:
        height = 512

    try:
        seed_input = input("\nSeed (для воспроизводимости, Enter для случайного): ").strip()
        seed = int(seed_input) if seed_input else None
    except ValueError:
        seed = None

    return {
        "prompt": prompt,
        "negative": negative,
        "steps": steps,
        "guidance": guidance,
        "width": width,
        "height": height,
        "seed": seed,
    }


def _safe_filename_from_prompt(prompt: str, limit: int = 50) -> str:
    # безопасное имя: убираем проблемные символы для Windows/Unix
    safe = prompt[:limit].strip().replace(" ", "_")
    for ch in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
        safe = safe.replace(ch, "_")
    return safe or "prompt"


def main():
    params = get_user_input()

    print("\n" + "=" * 50)
    print("ПАРАМЕТРЫ ГЕНЕРАЦИИ:")
    print(f"Промпт: {params['prompt']}")
    print(f"Негативный промпт: {params['negative']}")
    print(f"Шаги: {params['steps']}")
    print(f"Guidance scale: {params['guidance']}")
    print(f"Размер: {params['width']}x{params['height']}")
    print(f"Seed: {params['seed'] if params['seed'] is not None else 'случайный'}")
    print("=" * 50 + "\n")

    print("Загрузка модели...")
    t_0 = time.time()

    pipe = StableDiffusionPipeline.from_pretrained(MODEL_ID)
    # pipe.safety_checker = None  # при необходимости можно отключать
    pipe = pipe.to("cpu")

    print(f"Модель загружена за {time.time() - t_0:.2f} сек\n")

    generator = torch.Generator(device="cpu").manual_seed(params["seed"]) if params["seed"] is not None else None
    pipe.set_progress_bar_config(desc="Генерация изображения")

    print("Начало генерации...")
    gen_start = time.time()

    image = pipe(
        prompt=params["prompt"],
        negative_prompt=params["negative"],
        num_inference_steps=params["steps"],
        guidance_scale=params["guidance"],
        width=params["width"],
        height=params["height"],
        generator=generator,
    ).images[0]

    # ✅ Сохранение в data/output/
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_filename = _safe_filename_from_prompt(params["prompt"])
    out_path = OUTPUT_DIR / f"{timestamp}_{safe_filename}.png"

    image.save(out_path)

    print(f"\n✓ Изображение сохранено: {out_path}")
    print(f"✓ Время генерации: {time.time() - gen_start:.2f} секунд")
    print(f"✓ Общее время: {time.time() - t_0:.2f} секунд")


if __name__ == "__main__":
    main()
