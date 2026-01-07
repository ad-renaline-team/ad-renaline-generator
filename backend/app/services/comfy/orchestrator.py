"""
Orchestrator Module
Coordinates the complete generation pipeline: parameters → workflow → ComfyUI → results.
"""
from __future__ import annotations

import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .workflow_builder import build_workflow
from .comfyui_client import run_workflow, WaitMode, ProgressCallback


def _find_repo_root(start: Path) -> Path:
    for p in (start, *start.parents):
        if (p / "pyproject.toml").exists() or (p / "docker-compose.yml").exists() or (p / ".git").exists():
            return p
    return start


REPO_ROOT = _find_repo_root(Path(__file__).resolve())


class GenerationOrchestrator:
    def __init__(
        self,
        comfyui_server: str = "127.0.0.1:8000",
        params_dir: Optional[str] = None,
    ):
        self.comfyui_server = comfyui_server

        self.params_dir = Path(params_dir) if params_dir else (
            REPO_ROOT / "configs" / "workflows" / "comfy" / "params"
        )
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

        params_file: str | Path
        if save_params:
            params_file = self._save_parameters(params, output_prefix)
        else:
            params_file = self._create_temp_params(params)

        try:
            workflow_path = build_workflow(
                path_to_parameters=str(params_file),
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
        finally:
            if not save_params:
                try:
                    Path(params_file).unlink(missing_ok=True)
                except Exception:
                    pass

    def _save_parameters(self, params: dict[str, Any], output_prefix: str) -> Path:
        params_file = self.params_dir / f"{output_prefix}_params.json"
        with params_file.open("w", encoding="utf-8") as f:
            json.dump(params, f, indent=2, ensure_ascii=False)
        return params_file

    def _create_temp_params(self, params: dict[str, Any]) -> str:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(params, f, indent=2, ensure_ascii=False)
            return f.name
