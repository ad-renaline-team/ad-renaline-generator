"""
Workflow Builder Module
Creates ComfyUI workflows from templates and parameters.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.logger_config import setup_logger

logger = setup_logger(__name__, prefix="workflow")

VALID_SCENARIOS = {"product", "concept", "person"}
VALID_MODES = {"text2img", "img2img"}


class WorkflowBuilderError(Exception):
    """Base exception for workflow builder errors."""


class ParametersFileError(WorkflowBuilderError):
    """
    Raised when there's an issue with the provided parameters.

    NOTE: kept name for backward compatibility (even though params are no longer read from a file).
    """


class TemplateFileError(WorkflowBuilderError):
    """Raised when there's an issue with the template file."""


class OutputError(WorkflowBuilderError):
    """Raised when there's an issue saving the output workflow."""


def _safe_slug(value: str, max_len: int = 80) -> str:
    """Normalize a string into a filesystem-safe slug.

    Args:
        value: Input string to slugify.
        max_len: Maximum length for the slug.

    Returns:
        A lowercase slug containing letters, digits, underscores, or dashes.
    """
    value = value.strip().lower()
    value = re.sub(r"\s+", "_", value)
    value = re.sub(r"[^a-z0-9_\-]+", "", value)
    return value[:max_len] if value else "output"


def _load_json_file(file_path: Path, error_class: type[Exception], context: str) -> dict[str, Any]:
    """Load JSON from disk with structured error handling.

    Args:
        file_path: Path to the JSON file.
        error_class: Exception class to raise on errors.
        context: Human-readable description for logging/error messages.

    Returns:
        Parsed JSON data as a dict.

    Raises:
        Exception: Re-raised as error_class on IO or JSON parsing failures.
    """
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


def _validate_inputs(scenario: str, prompt: str, negative_prompt: str) -> str:
    """Validate workflow input parameters and normalize scenario.

    Args:
        scenario: Workflow scenario name.
        prompt: Positive prompt text.
        negative_prompt: Negative prompt text.

    Returns:
        Normalized scenario string.

    Raises:
        ParametersFileError: If any parameter is missing or invalid.
    """
    if not isinstance(scenario, str) or not scenario.strip():
        raise ParametersFileError("Parameter 'scenario' must be a non-empty string")

    scenario = scenario.strip()
    if scenario not in VALID_SCENARIOS:
        raise ParametersFileError(
            f"Invalid scenario: '{scenario}'. Must be one of: {', '.join(sorted(VALID_SCENARIOS))}"
        )

    for key, val in (("prompt", prompt), ("negative_prompt", negative_prompt)):
        if not isinstance(val, str) or not val.strip():
            raise ParametersFileError(f"Parameter '{key}' must be a non-empty string")

    return scenario


def _find_node_by_type(workflow: dict[str, Any], node_type: str) -> str:
    """Find the first node id matching a ComfyUI node class type.

    Args:
        workflow: Parsed workflow dictionary.
        node_type: ComfyUI class_type to search for.

    Returns:
        Node id as a string.

    Raises:
        TemplateFileError: If no matching node is found.
    """
    for node_id, node_data in workflow.items():
        if isinstance(node_data, dict) and node_data.get("class_type") == node_type:
            return str(node_id)
    raise TemplateFileError(f"Node type '{node_type}' not found in workflow template")


def _find_nodes_by_type(workflow: dict[str, Any], node_type: str) -> list[str]:
    """Find all node ids matching a ComfyUI node class type.

    Args:
        workflow: Parsed workflow dictionary.
        node_type: ComfyUI class_type to search for.

    Returns:
        List of matching node ids as strings.
    """
    ids: list[str] = []
    for node_id, node_data in workflow.items():
        if isinstance(node_data, dict) and node_data.get("class_type") == node_type:
            ids.append(str(node_id))
    return ids


def build_workflow(
    scenario: str,
    prompt: str,
    negative_prompt: str,
    output_path: str,
    mode: str = "text2img",
    init_image: str | None = None,
    seed: int | None = None,
    denoise: float | None = None,
) -> Path:
    """
    Build a workflow from explicit parameters and a template and save it under:
      configs/workflows/comfy/generated/ (path comes from app.core.config)

    Args:
        scenario: One of: product | concept | person
        prompt: Positive prompt (non-empty)
        negative_prompt: Negative prompt (non-empty)
        output_path: Prefix for SaveImage filename_prefix + used in output workflow filename.
        mode: text2img | img2img (default: text2img)
        init_image: Uploaded image reference for img2img (LoadImage input)
        seed: Optional seed override for KSampler
        denoise: Optional denoise override for KSampler

    Returns:
        Path to saved workflow file.

    Raises:
        ParametersFileError: If inputs are missing or invalid.
        TemplateFileError: If the template structure is invalid.
        OutputError: If the workflow cannot be written to disk.
    """
    if not output_path or not isinstance(output_path, str) or not output_path.strip():
        raise ParametersFileError("Parameter 'output_path' cannot be empty")

    if mode not in VALID_MODES:
        raise ParametersFileError(
            f"Invalid mode: '{mode}'. Must be one of: {', '.join(sorted(VALID_MODES))}"
        )

    scenario = _validate_inputs(scenario, prompt, negative_prompt)

    # templates are stored in WORKFLOW_TEMPLATES_DIR (configs/workflows/comfy/templates)
    template_suffix = "_img2img_template.json" if mode == "img2img" else "_template.json"
    template_path = Path(settings.WORKFLOW_TEMPLATES_DIR) / f"{scenario}{template_suffix}"
    workflow = _load_json_file(template_path, TemplateFileError, f"template file for scenario '{scenario}'")

    # Your templates contain 2 KSampler, but both reference the same prompt nodes.
    # Using the first KSampler is enough for prompt IDs; still validate structure.
    ksampler_node_id = _find_node_by_type(workflow, "KSampler")
    ksampler_node_ids = _find_nodes_by_type(workflow, "KSampler")
    save_image_node_ids = _find_nodes_by_type(workflow, "SaveImage")
    if not save_image_node_ids:
        raise TemplateFileError("Node type 'SaveImage' not found in workflow template")

    try:
        pos_encoder_id = str(workflow[ksampler_node_id]["inputs"]["positive"][0])
        neg_encoder_id = str(workflow[ksampler_node_id]["inputs"]["negative"][0])
    except (KeyError, IndexError, TypeError) as e:
        raise TemplateFileError(f"Failed to extract prompt encoder IDs from KSampler: {e}") from e

    base_pos = workflow[pos_encoder_id]["inputs"].get("text", "")
    base_neg = workflow[neg_encoder_id]["inputs"].get("text", "")

    workflow[pos_encoder_id]["inputs"]["text"] = f"{base_pos}, {prompt}".strip().strip(",")
    workflow[neg_encoder_id]["inputs"]["text"] = f"{base_neg}, {negative_prompt}".strip().strip(",")

    if mode == "img2img":
        if not init_image or not isinstance(init_image, str) or not init_image.strip():
            raise ParametersFileError("Parameter 'init_image' must be a non-empty string for img2img mode")

        load_image_node_id = _find_node_by_type(workflow, "LoadImage")
        workflow[load_image_node_id]["inputs"]["image"] = init_image

    if seed is not None or denoise is not None:
        for ksampler_id in ksampler_node_ids:
            inputs = workflow[ksampler_id]["inputs"]
            if seed is not None:
                inputs["seed"] = int(seed)
            if denoise is not None:
                inputs["denoise"] = float(denoise)

    # update all SaveImage nodes
    for save_id in save_image_node_ids:
        workflow[save_id]["inputs"]["filename_prefix"] = output_path

    Path(settings.GENERATED_WORKFLOWS_DIR).mkdir(parents=True, exist_ok=True)
    out_name = f"{_safe_slug(output_path)}_{scenario}.json" 
    output_file = Path(settings.GENERATED_WORKFLOWS_DIR) / out_name

    try:
        with output_file.open("w", encoding="utf-8") as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
    except (PermissionError, OSError) as e:
        raise OutputError(f"Error saving workflow to {output_file}: {e}") from e

    logger.info(f"Workflow saved: {output_file}")
    return output_file
