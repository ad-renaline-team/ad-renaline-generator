from __future__ import annotations

from pathlib import Path
from typing import Iterable, cast

from PIL import Image, ImageDraw, ImageFont
from PIL.ImageFont import FreeTypeFont


class TextLayoutService:
    def __init__(
        self,
        font_path: str | None = None,
        fonts_folder: str | Path | None = None,
    ) -> None:
        self.font_path = font_path
        self.fonts_folder = Path(fonts_folder) if fonts_folder else None

    def apply_text(
        self,
        image_path: str,
        text_title: str,
        text_subtitle: str,
        text_body: str,
        text_position: str | None = None,
        output_path: str | None = None,
    ) -> str:
        with Image.open(image_path) as base_image:
            output_format = base_image.format
            image = base_image.convert("RGBA")

        draw = ImageDraw.Draw(image)

        width, height = image.size
        padding = int(min(width, height) * 0.06)
        max_text_width = int(width * 0.7)
        max_text_height = height - 2 * padding

        scale = min(width / 1920, height / 1080)
        base_title_size = max(32, int(88 * scale))
        base_subtitle_size = max(22, int(48 * scale))
        base_body_size = max(18, int(36 * scale))

        sections, layout_lines, block_width, block_height = self._fit_text_to_area(
            draw=draw,
            text_title=text_title,
            text_subtitle=text_subtitle,
            text_body=text_body,
            base_title_size=base_title_size,
            base_subtitle_size=base_subtitle_size,
            base_body_size=base_body_size,
            max_width=max_text_width,
            max_height=max_text_height,
        )

        if not sections:
            raise ValueError("at least one text section must be provided")

        vert_align, horiz_align = self._parse_position(text_position)
        block_x = self._aligned_position(width, block_width, padding, horiz_align)
        block_y = self._aligned_position(height, block_height, padding, vert_align)

        bg_pad = int(max(12, min(width, height) * 0.015))
        bg_left = max(0, block_x - bg_pad)
        bg_top = max(0, block_y - bg_pad)
        bg_right = min(width, block_x + block_width + bg_pad)
        bg_bottom = min(height, block_y + block_height + bg_pad)

        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.rectangle(
            (bg_left, bg_top, bg_right, bg_bottom),
            fill=(0, 0, 0, 190),
        )
        image = Image.alpha_composite(image, overlay)
        draw = ImageDraw.Draw(image)

        stroke_width = max(2, int(4 * scale))
        cursor_y = block_y
        for line_text, font, line_width, line_height, line_gap in layout_lines:
            if horiz_align == "center":
                cursor_x = block_x + (block_width - line_width) / 2
            elif horiz_align == "right":
                cursor_x = block_x + (block_width - line_width)
            else:
                cursor_x = block_x

            draw.text(
                (cursor_x, cursor_y),
                line_text,
                font=font,
                fill=(255, 255, 255, 255),
                stroke_width=stroke_width,
                stroke_fill=(0, 0, 0, 220),
            )
            cursor_y += line_height + line_gap

        out_path = self._resolve_output_path(image_path, output_path)
        if out_path.suffix.lower() in {".jpg", ".jpeg"}:
            image = image.convert("RGB")
        image.save(out_path, format=output_format)
        return str(out_path)

    def _fit_text_to_area(
        self,
        draw: ImageDraw.ImageDraw,
        text_title: str,
        text_subtitle: str,
        text_body: str,
        base_title_size: int,
        base_subtitle_size: int,
        base_body_size: int,
        max_width: int,
        max_height: int,
        min_scale: float = 0.4,
    ) -> tuple[
        list[tuple[str, FreeTypeFont, int]],
        list[tuple[str, FreeTypeFont, int, int, int]],
        int,
        int,
    ]:
        """Автоматически уменьшает шрифт, если текст не помещается."""
        scale = 1.0
        step = 0.05

        while scale >= min_scale:
            title_font, title_size = self._load_font(
                max(12, int(base_title_size * scale)), bold=True
            )
            subtitle_font, subtitle_size = self._load_font(
                max(12, int(base_subtitle_size * scale)), bold=False
            )
            body_font, body_size = self._load_font(
                max(12, int(base_body_size * scale)), bold=False
            )

            sections = [
                (text_title, title_font, title_size),
                (text_subtitle, subtitle_font, subtitle_size),
                (text_body, body_font, body_size),
            ]
            sections = [(t, f, s) for t, f, s in sections if t and t.strip()]

            if not sections:
                return [], [], 0, 0

            layout_lines, block_width, block_height = self._build_layout(
                draw=draw,
                sections=sections,
                max_width=max_width,
            )

            if block_height <= max_height:
                return sections, layout_lines, block_width, block_height

            scale -= step

        return sections, layout_lines, block_width, block_height

    def _resolve_output_path(self, image_path: str, output_path: str | None) -> Path:
        if output_path:
            return Path(output_path)
        path = Path(image_path)
        return path.with_name(f"{path.stem}_layout{path.suffix}")

    def _load_font(self, size: int, bold: bool) -> tuple[FreeTypeFont, int]:
        size = max(size, 12)
        if self.font_path:
            try:
                return ImageFont.truetype(self.font_path, size=size), size
            except OSError:
                pass

        candidates = []
        if bold:
            candidates.append("Montserrat-VariableFont_wght.ttf")
            candidates.append("Montserrat-Bold.ttf")
            candidates.append("DejaVuSans-Bold.ttf")
        candidates.append("Montserrat-VariableFont_wght.ttf")
        candidates.append("Montserrat-Regular.ttf")
        candidates.append("DejaVuSans.ttf")
        for candidate in candidates:
            try:
                if self.fonts_folder:
                    return ImageFont.truetype(
                        self.fonts_folder / candidate, size=size
                    ), size
                return ImageFont.truetype(candidate, size=size), size
            except OSError:
                continue

        return cast(FreeTypeFont, ImageFont.load_default(size=size)), size

    def _build_layout(
        self,
        draw: ImageDraw.ImageDraw,
        sections: Iterable[tuple[str, FreeTypeFont, int]],
        max_width: int,
    ) -> tuple[list[tuple[str, FreeTypeFont, int, int, int]], int, int]:
        lines: list[tuple[str, FreeTypeFont, int, int, int]] = []
        block_width = 0
        block_height = 0
        sections_list = list(sections)
        for section_index, (text, font, size) in enumerate(sections_list):
            line_gap = max(int(size * 0.3), 4)
            section_gap = max(int(size * 0.8), 10)
            wrapped_lines = self._wrap_text(text, font, max_width, draw)
            is_last_section = section_index == len(sections_list) - 1
            for line_index, line in enumerate(wrapped_lines):
                line_width, line_height = self._measure_text(draw, line, font)
                block_width = max(block_width, line_width)
                is_last_line = line_index == len(wrapped_lines) - 1
                if is_last_line and not is_last_section:
                    gap_after = section_gap
                elif is_last_line:
                    gap_after = 0
                else:
                    gap_after = line_gap
                lines.append((line, font, line_width, line_height, gap_after))
                block_height += line_height + gap_after
        return lines, block_width, block_height

    def _wrap_text(
        self,
        text: str,
        font: FreeTypeFont,
        max_width: int,
        draw: ImageDraw.ImageDraw,
    ) -> list[str]:
        lines: list[str] = []
        for paragraph in text.splitlines():
            words = paragraph.split()
            if not words:
                lines.append("")
                continue
            current_line = words[0]
            current_line = self._fit_word(current_line, font, max_width, draw, lines)
            for word in words[1:]:
                candidate = f"{current_line} {word}"
                candidate_width, _ = self._measure_text(draw, candidate, font)
                if candidate_width <= max_width:
                    current_line = candidate
                else:
                    lines.append(current_line)
                    current_line = self._fit_word(word, font, max_width, draw, lines)
            lines.append(current_line)
        return lines

    def _fit_word(
        self,
        word: str,
        font: FreeTypeFont,
        max_width: int,
        draw: ImageDraw.ImageDraw,
        lines: list[str],
    ) -> str:
        word_width, _ = self._measure_text(draw, word, font)
        if word_width <= max_width:
            return word

        current = ""
        for char in word:
            candidate = current + char
            candidate_width, _ = self._measure_text(draw, candidate, font)
            if candidate_width <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = char
        return current

    def _measure_text(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        font: FreeTypeFont,
    ) -> tuple[int, int]:
        bbox = draw.textbbox((0, 0), text, font=font)
        return int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])

    def _parse_position(self, text_position: str | None) -> tuple[str, str]:
        if not text_position:
            return "center", "center"
        tokens = text_position.strip().lower().split()
        vert = None
        horiz = None
        for token in tokens:
            if token in {"top", "up"}:
                vert = "top"
            elif token in {"bottom", "down"}:
                vert = "bottom"
            elif token in {"center", "middle"} and vert is None:
                vert = "center"
            if token in {"left", "right"}:
                horiz = token
            elif token in {"center", "middle"} and horiz is None:
                horiz = "center"
        return vert or "center", horiz or "center"

    def _aligned_position(
        self,
        canvas_size: int,
        block_size: int,
        padding: int,
        align: str,
    ) -> int:
        if align == "top" or align == "left":
            position = padding
        elif align == "bottom" or align == "right":
            position = canvas_size - padding - block_size
        else:
            position = int((canvas_size - block_size) / 2)
        return max(padding, min(position, canvas_size - padding - block_size))
