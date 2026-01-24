"""
Orchestrator Module
Coordinates the complete generation pipeline: parameters → workflow → ComfyUI → results.
"""
from __future__ import annotations

import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.core.config import settings
from .workflow_builder import build_workflow
from .comfyui_client import ComfyUIClient, run_workflow, WaitMode, ProgressCallback


class GenerationOrchestrator:
    """Coordinate workflow creation, execution, and result collection."""

    def __init__(
        self,
        comfyui_server: str = "127.0.0.1:8188",
        params_dir: Optional[str] = None,
    ):
        """Initialize the orchestrator.

        Args:
            comfyui_server: Host and port for ComfyUI.
            params_dir: Directory for persisted parameter snapshots.
        """
        self.comfyui_server = comfyui_server

        # Default params dir: рядом с generated (configs/workflows/comfy/params)
        default_params_dir = Path(settings.GENERATED_WORKFLOWS_DIR).parent / "params"
        self.params_dir = Path(params_dir) if params_dir else default_params_dir
        self.params_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        params: dict[str, Any],
        output_prefix: Optional[str] = None,
        seed: Optional[int] = None,
        wait: bool = True,
        wait_timeout: Optional[float] = None,
        save_params: bool = True,
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
        """Generate images for a text-to-image workflow.

        Args:
            params: Prompt parameters containing scenario and prompts.
            output_prefix: Optional filename prefix for outputs.
            seed: Optional seed override.
            wait: Whether to wait for completion.
            wait_timeout: Maximum wait time in seconds.
            save_params: Whether to persist parameters to disk.
            on_progress: Optional callback for progress updates.

        Returns:
            Dictionary containing prompt_id, history, and output images.
        """
        if output_prefix is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_prefix = f"generated_{timestamp}"

        # Сохраняем параметры только для воспроизводимости — workflow_builder их не читает
        if save_params:
            self._save_parameters(params, output_prefix)

        workflow_path = build_workflow(
            scenario=str(params.get("scenario", "")),
            prompt=str(params.get("prompt", "")),
            negative_prompt=str(params.get("negative_prompt", "")),
            output_path=output_prefix,
            seed=seed,
        )

        return run_workflow(
            workflow_path=workflow_path,
            server_address=self.comfyui_server,
            wait=wait,
            wait_mode=WaitMode.AUTO,
            wait_timeout=wait_timeout,
            on_progress=on_progress,
        )

    def generate_variations(
        self,
        params: dict[str, Any],
        init_image_path: str | Path,
        variants: int = 3,
        denoise: float = 0.6,
        seed: Optional[int] = None,
        output_prefix: Optional[str] = None,
        wait: bool = True,
        wait_timeout: Optional[float] = None,
        save_params: bool = True,
        on_progress: Optional[ProgressCallback] = None,
        upload_endpoint: str = "upload/image",
        upload_subfolder: str = "input",
    ) -> dict[str, Any]:
        """Generate multiple img2img variations from an initial image.

        Args:
            params: Prompt parameters containing scenario and prompts.
            init_image_path: Path to the initial image for img2img.
            variants: Number of variations to generate.
            denoise: Denoise strength for the img2img sampler.
            seed: Optional base seed for deterministic variations.
            output_prefix: Optional filename prefix for outputs.
            wait: Whether to wait for completion.
            wait_timeout: Maximum wait time in seconds.
            save_params: Whether to persist parameters to disk.
            on_progress: Optional callback for progress updates.
            upload_endpoint: ComfyUI upload endpoint.
            upload_subfolder: ComfyUI upload subfolder.

        Returns:
            Dictionary with combined output images and per-variant results.

        Raises:
            ValueError: If variants is less than 1.
            FileNotFoundError: If init_image_path does not exist.
        """
        if variants < 1:
            raise ValueError("variants must be >= 1")

        init_path = Path(init_image_path).resolve()
        if not init_path.is_file():
            raise FileNotFoundError(f"init_image_path not found: {init_path}")

        if output_prefix is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_prefix = f"variation_{timestamp}"

        upload_ref = self._upload_image(
            image_path=init_path,
            endpoint=upload_endpoint,
            subfolder=upload_subfolder,
        )

        results: list[dict[str, Any]] = []
        output_images: list[str] = []
        base_seed = seed if seed is not None else random.randint(0, 2**63 - 1)

        for idx in range(variants):
            variant_prefix = f"{output_prefix}_v{idx + 1}"
            variant_seed = base_seed + idx
            if save_params:
                params_payload = {
                    **params,
                    "init_image": upload_ref,
                    "denoise": denoise,
                    "seed": variant_seed,
                }
                self._save_parameters(params_payload, variant_prefix)

            workflow_path = build_workflow(
                scenario=str(params.get("scenario", "")),
                prompt=str(params.get("prompt", "")),
                negative_prompt=str(params.get("negative_prompt", "")),
                output_path=variant_prefix,
                mode="img2img",
                init_image=upload_ref,
                seed=variant_seed,
                denoise=denoise,
            )

            res = run_workflow(
                workflow_path=workflow_path,
                server_address=self.comfyui_server,
                wait=wait,
                wait_mode=WaitMode.AUTO,
                wait_timeout=wait_timeout,
                on_progress=on_progress,
            )
            results.append(res)
            output_images.extend(res.get("output_images", []) or [])

        return {
            "is_success": bool(output_images),
            "output_images": output_images,
            "results": results,
        }

    def _save_parameters(self, params: dict[str, Any], output_prefix: str) -> Path:
        """Persist parameters alongside generated workflows.

        Args:
            params: Parameters to save.
            output_prefix: Prefix for the saved filename.

        Returns:
            Path to the saved JSON file.
        """
        params_file = self.params_dir / f"{output_prefix}_params.json"
        with params_file.open("w", encoding="utf-8") as f:
            json.dump(params, f, indent=2, ensure_ascii=False)
        return params_file

    def _upload_image(self, image_path: Path, endpoint: str, subfolder: str) -> str:
        """Upload an image to ComfyUI and return its reference string."""
        client = ComfyUIClient(server_address=self.comfyui_server)
        info = client.upload_image(
            file_path=image_path,
            subfolder=subfolder,
            endpoint=endpoint,
        )
        return self._format_uploaded_image_ref(info)

    @staticmethod
    def _format_uploaded_image_ref(upload_info: dict[str, Any]) -> str:
        """Format a ComfyUI upload response into a reference string.

        Args:
            upload_info: JSON response from the ComfyUI upload endpoint.

        Returns:
            Reference string suitable for LoadImage nodes.

        Raises:
            ValueError: If the upload response is missing a name.
        """
        name = upload_info.get("name") or upload_info.get("filename")
        if not name or not isinstance(name, str):
            raise ValueError(f"Invalid upload response: {upload_info}")
        subfolder = str(upload_info.get("subfolder") or "").strip()
        if subfolder:
            return f"{subfolder}/{name}"
        return name
