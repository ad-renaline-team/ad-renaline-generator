"""
Workflow Builder Module
Creates ComfyUI workflows from templates and parameters.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.core.logger_config import setup_logger

logger = setup_logger(__name__, prefix="workflow")

VALID_SCENARIOS = {"product", "concept", "person"}
REQUIRED_PARAMETERS = {"scenario", "prompt", "negative_prompt"}


class WorkflowBuilderError(Exception):
    """Base exception for workflow builder errors."""


class ParametersFileError(WorkflowBuilderError):
    """Raised when there's an issue with the parameters file."""


class TemplateFileError(WorkflowBuilderError):
    """Raised when there's an issue with the template file."""


class OutputError(WorkflowBuilderError):
    """Raised when there's an issue saving the output workflow."""


def _find_repo_root(start: Path) -> Path:
    for p in (start, *start.parents):
        if (p / "pyproject.toml").exists() or (p / "docker-compose.yml").exists() or (p / ".git").exists():
            return p
    return start


REPO_ROOT = _find_repo_root(Path(__file__).resolve())

TEMPLATES_DIR = REPO_ROOT / "configs" / "workflows" / "comfy" / "templates"
OUTPUT_WORKFLOWS_DIR = REPO_ROOT / "configs" / "workflows" / "comfy" / "generated"


def _safe_slug(value: str, max_len: int = 80) -> str:
    value = value.strip().lower()
    value = re.sub(r"\s+", "_", value)
    value = re.sub(r"[^a-z0-9_\-]+", "", value)
    return value[:max_len] if value else "output"


def _load_json_file(file_path: Path, error_class: type[Exception], context: str) -> dict[str, Any]:
    logger.debug(f"Loading {context}: {file_path}")

    if not file_path.exists():
        msg = f"{context} not found: {file_path}"
        logger.error(msg)
        raise error_class(msg)

    try:
        with file_path.open(encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        msg = f"Invalid JSON in {context}: {e}"
        logger.error(msg)
        raise error_class(msg) from e
    except (PermissionError, OSError) as e:
        msg = f"Error reading {context}: {e}"
        logger.error(msg)
        raise error_class(msg) from e


def _validate_parameters(parameters: dict[str, Any]) -> str:
    missing = [p for p in REQUIRED_PARAMETERS if p not in parameters]
    if missing:
        msg = f"Missing required parameters: {', '.join(missing)}"
        logger.error(msg)
        raise ParametersFileError(msg)

    scenario = parameters.get("scenario")
    if not isinstance(scenario, str):
        raise ParametersFileError("Parameter 'scenario' must be a string")

    if scenario not in VALID_SCENARIOS:
        raise ParametersFileError(
            f"Invalid scenario: '{scenario}'. Must be one of: {', '.join(sorted(VALID_SCENARIOS))}"
        )

    for key in ("prompt", "negative_prompt"):
        val = parameters.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ParametersFileError(f"Parameter '{key}' must be a non-empty string")

    return scenario


def _find_node_by_type(workflow: dict[str, Any], node_type: str) -> str:
    for node_id, node_data in workflow.items():
        if isinstance(node_data, dict) and node_data.get("class_type") == node_type:
            return str(node_id)
    raise TemplateFileError(f"Node type '{node_type}' not found in workflow template")


def build_workflow(path_to_parameters: str, output_path: str) -> Path:
    """
    Build a workflow from parameters and template and save it under:
      configs/workflows/comfy/generated/

    Args:
        path_to_parameters: Path to JSON file with generation parameters.
        output_path: Prefix for SaveImage filename_prefix + used in output workflow filename.

    Returns:
        Path to saved workflow file.
    """
    if not path_to_parameters:
        raise ParametersFileError("Parameter 'path_to_parameters' cannot be empty")
    if not output_path:
        raise ParametersFileError("Parameter 'output_path' cannot be empty")

    parameters_path = Path(path_to_parameters)
    params = _load_json_file(parameters_path, ParametersFileError, "parameters file")
    scenario = _validate_parameters(params)

    template_path = TEMPLATES_DIR / f"{scenario}_template.json"
    workflow = _load_json_file(template_path, TemplateFileError, f"template file for scenario '{scenario}'")

    ksampler_node_id = _find_node_by_type(workflow, "KSampler")
    save_image_node_id = _find_node_by_type(workflow, "SaveImage")

    try:
        pos_encoder_id = str(workflow[ksampler_node_id]["inputs"]["positive"][0])
        neg_encoder_id = str(workflow[ksampler_node_id]["inputs"]["negative"][0])
    except (KeyError, IndexError, TypeError) as e:
        raise TemplateFileError(f"Failed to extract prompt encoder IDs from KSampler: {e}") from e

    base_pos = workflow[pos_encoder_id]["inputs"].get("text", "")
    base_neg = workflow[neg_encoder_id]["inputs"].get("text", "")

    workflow[pos_encoder_id]["inputs"]["text"] = f"{base_pos}, {params['prompt']}".strip().strip(",")
    workflow[neg_encoder_id]["inputs"]["text"] = f"{base_neg}, {params['negative_prompt']}".strip().strip(",")

    workflow[save_image_node_id]["inputs"]["filename_prefix"] = output_path

    OUTPUT_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{_safe_slug(output_path)}_{scenario}.json"
    output_file = OUTPUT_WORKFLOWS_DIR / out_name

    try:
        with output_file.open("w", encoding="utf-8") as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
    except (PermissionError, OSError) as e:
        raise OutputError(f"Error saving workflow to {output_file}: {e}") from e

    logger.info(f"Workflow saved: {output_file}")
    return output_file
