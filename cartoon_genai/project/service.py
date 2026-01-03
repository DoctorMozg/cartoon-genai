from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents import generate_series_plan
from cartoon_genai.groups import Group, load_group
from cartoon_genai.project.schemas import (
    ArcPhase,
    CharacterArc,
    EpisodePlan,
    FaceSlap,
    GuestCharacter,
    Project,
    Secret,
    SeriesPlan,
    TensionPoint,
)
from cartoon_genai.project.schemas.series_spec import SeriesPlanSpec
from cartoon_genai.project.storage import (
    get_project_path,
    save_project,
    save_prompt,
    save_series,
    slugify,
)

logger = logging.getLogger(__name__)


def _spec_to_series(
    spec: SeriesPlanSpec, group_id: str, initial_prompt: str
) -> SeriesPlan:
    arc = {
        phase.name: ArcPhase(purpose=phase.purpose, episodes=phase.episodes)
        for phase in spec.arc_phases
    }

    episodes = [
        EpisodePlan(
            number=ep.number,
            title=ep.title,
            purpose=ep.purpose,
            cliffhanger=ep.cliffhanger,
            tension=ep.tension,
            secrets_revealed=ep.secrets_revealed,
            character_focus=ep.character_focus,
            guests=ep.guests,
        )
        for ep in spec.episodes
    ]

    guest_characters = [
        GuestCharacter(
            id=g.id,
            name=g.name,
            description=g.description,
            visual_prompt=g.visual_prompt,
            voice_id=g.voice_id,
        )
        for g in spec.guest_characters
    ]

    character_arcs = {
        arc.character_id: CharacterArc(
            start=arc.start,
            midpoint=arc.midpoint,
            end=arc.end,
            transformation=arc.transformation,
        )
        for arc in spec.character_arcs
    }

    secrets = [
        Secret(
            id=s.id,
            revealed_in=s.revealed_in,
            known_by=s.known_by,
        )
        for s in spec.secrets
    ]

    tension_wave = [
        TensionPoint(episode=ep.number, tension=ep.tension) for ep in spec.episodes
    ]

    face_slaps = [
        FaceSlap(
            episode=fs.episode,
            setup_starts=fs.setup_starts,
            target=fs.target,
            buildup=fs.buildup,
            payoff=fs.payoff,
        )
        for fs in spec.face_slaps
    ]

    return SeriesPlan(
        group=group_id,
        title=spec.title,
        genre=spec.genre,
        initial_prompt=initial_prompt,
        episode_count=spec.episode_count,
        arc=arc,
        episodes=episodes,
        character_arcs=character_arcs,
        secrets=secrets,
        tension_wave=tension_wave,
        guest_characters=guest_characters,
        face_slaps=face_slaps,
    )


async def create_serial_project(group_id: str, user_prompt: str) -> tuple[Project, str]:
    logger.info("Creating serial project for group: %s", group_id)

    group: Group = load_group(group_id)

    spec = await generate_series_plan(group, user_prompt)
    series = _spec_to_series(spec, group_id, user_prompt)

    project_id = slugify(series.title)
    project = Project(
        name=series.title,
        group=group_id,
        mode="serial",
    )

    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    save_project(project, project_id)
    save_series(series, project_id)
    save_prompt(user_prompt, project_id)

    logger.info("Serial project created: %s", project_id)
    return project, project_id


async def create_standalone_project(
    group_id: str, user_prompt: str, project_name: str
) -> tuple[Project, str]:
    logger.info("Creating standalone project: %s", project_name)

    project_id = slugify(project_name)
    project = Project(
        name=project_name,
        group=group_id,
        mode="standalone",
    )

    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    save_project(project, project_id)
    save_prompt(user_prompt, project_id)

    logger.info("Standalone project created: %s", project_id)
    return project, project_id


def read_prompt_file(prompt_path: Path) -> str:
    logger.debug("Reading prompt file: %s", prompt_path)

    content = prompt_path.read_text().strip()
    logger.info("Prompt loaded: %d characters", len(content))

    return content
