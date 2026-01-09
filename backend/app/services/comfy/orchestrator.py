"""
Orchestrator Module
Coordinates the complete generation pipeline: parameters → workflow → ComfyUI → results.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.core.config import GENERATED_WORKFLOWS_DIR
from .workflow_builder import build_workflow
from .comfyui_client import run_workflow, WaitMode, ProgressCallback


class GenerationOrchestrator:
    def __init__(
        self,
        comfyui_server: str = "127.0.0.1:8000",
        params_dir: Optional[str] = None,
    ):
        self.comfyui_server = comfyui_server

        # Default params dir: рядом с generated (configs/workflows/comfy/params)
        default_params_dir = GENERATED_WORKFLOWS_DIR.parent / "params"
        self.params_dir = Path(params_dir) if params_dir else default_params_dir
        self.params_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        params: dict[str, Any],
        output_prefix: Optional[str] = None,
        wait: bool = True,
        wait_timeout: Optional[float] = None,
        save_params: bool = True,
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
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
        )

        return run_workflow(
            workflow_path=workflow_path,
            server_address=self.comfyui_server,
            wait=wait,
            wait_mode=WaitMode.AUTO,
            wait_timeout=wait_timeout,
            on_progress=on_progress,
        )

    def _save_parameters(self, params: dict[str, Any], output_prefix: str) -> Path:
        params_file = self.params_dir / f"{output_prefix}_params.json"
        with params_file.open("w", encoding="utf-8") as f:
            json.dump(params, f, indent=2, ensure_ascii=False)
        return params_file
