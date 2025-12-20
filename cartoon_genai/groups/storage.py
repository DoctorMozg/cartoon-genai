from __future__ import annotations

import logging
from pathlib import Path

import yaml

from cartoon_genai.groups.constants import GROUP_MANIFEST
from cartoon_genai.groups.schemas import Group
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)


def get_library_path() -> Path:
    return Path(settings.library_path)


def get_group_path(group_id: str) -> Path:
    return get_library_path() / group_id


def save_group(group: Group) -> Path:
    group_path = get_group_path(group.id)
    group_path.mkdir(parents=True, exist_ok=True)

    yaml_path = group_path / GROUP_MANIFEST
    logger.info("Saving group to: %s", yaml_path)

    content = yaml.dump(
        group.model_dump(),
        default_flow_style=False,
        allow_unicode=True,
    )
    yaml_path.write_text(content)

    logger.debug("Group saved successfully")
    return yaml_path


def load_group(group_id: str) -> Group:
    yaml_path = get_group_path(group_id) / "group.yaml"
    logger.info("Loading group from: %s", yaml_path)

    data = yaml.safe_load(yaml_path.read_text())
    group = Group.model_validate(data)

    logger.debug("Group loaded: %s", group.name)
    return group


def list_groups() -> list[str]:
    library_path = get_library_path()
    logger.debug("Listing groups in: %s", library_path)

    if not library_path.exists():
        return []

    groups = [
        d.name
        for d in library_path.iterdir()
        if d.is_dir() and (d / GROUP_MANIFEST).exists()
    ]

    logger.info("Found %d groups", len(groups))
    return sorted(groups)


def group_exists(group_id: str) -> bool:
    return (get_group_path(group_id) / GROUP_MANIFEST).exists()


def save_image(group_id: str, filename: str, content: bytes) -> Path:
    image_path = get_group_path(group_id) / filename
    logger.debug("Saving image: %s", image_path)

    image_path.write_bytes(content)

    return image_path
