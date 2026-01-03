from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents import (
    BibleUpdaterContext,
    ScriptContext,
    analyze_episode,
    update_story_bible,
)
from cartoon_genai.commons.genres import get_genre
from cartoon_genai.groups import Group, load_group
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import (
    EpisodePlan,
    GuestCharacter,
    SeriesPlan,
    StoryBible,
)
from cartoon_genai.project.storage import (
    create_story_bible,
    load_story_bible,
    save_story_bible,
)
from cartoon_genai.script.pipeline import run_script_pipeline
from cartoon_genai.script.schemas import ModeType, Script, TitleCard
from cartoon_genai.script.schemas.script import (
    DialogueScene,
    EffectScene,
    EstablishingScene,
    ScriptScene,
)
from cartoon_genai.script.schemas.script_spec import SceneSpec, ScriptSpec
from cartoon_genai.script.storage import load_script, save_script, script_exists

logger = logging.getLogger(__name__)


def _create_scene_from_spec(
    s: SceneSpec,
) -> DialogueScene | EffectScene | EstablishingScene:
    if s.scene_type == "effect":
        return EffectScene(
            id=s.id,
            location=s.location,
            surroundings=s.surroundings,
            description=s.description,
            motion_type=s.motion_type,
            transition=s.transition,
            text=s.text,
            duration=s.duration,
        )
    if s.scene_type == "establishing":
        return EstablishingScene(
            id=s.id,
            location=s.location,
            surroundings=s.surroundings,
            description=s.description,
            motion_type=s.motion_type,
            transition=s.transition,
            text=s.text,
        )
    return DialogueScene(
        id=s.id,
        location=s.location,
        surroundings=s.surroundings,
        description=s.description,
        motion_type=s.motion_type,
        transition=s.transition,
        character=s.character,
        text=s.text,
        box_type=s.box_type,
    )


def _spec_to_script(
    spec: ScriptSpec,
    group_id: str,
    mode: ModeType,
    episode_number: int | None = None,
    previous_events: list[str] | None = None,
) -> Script:
    scenes = [_create_scene_from_spec(s) for s in spec.scenes]

    title_card = None
    if spec.title_card:
        title_card = TitleCard(
            tagline=spec.title_card.tagline,
            description=spec.title_card.description,
        )

    return Script(
        title=spec.title,
        group=group_id,
        mode=mode,
        episode_number=episode_number,
        previous_events=previous_events or [],
        title_card=title_card,
        scenes=scenes,
    )


def _get_episode_guests(
    episode: EpisodePlan,
    all_guests: list[GuestCharacter],
) -> list[GuestCharacter]:
    guest_ids = set(episode.guests)
    return [g for g in all_guests if g.id in guest_ids]


def _get_previous_events(
    series_episodes: list[EpisodePlan],
    current_episode: int,
) -> list[str]:
    events = []
    for ep in series_episodes:
        if ep.number < current_episode:
            summary = ep.purpose
            if ep.cliffhanger:
                summary += f" — {ep.cliffhanger}"
            events.append(summary)
    return events


ENDING_SCENE_COUNT = 5


def _get_previous_ending(
    project_id: str,
    current_episode: int,
) -> list[ScriptScene]:
    if current_episode <= 1:
        return []

    prev_episode = current_episode - 1
    if not script_exists(project_id, prev_episode):
        logger.debug("Previous episode %d script not found", prev_episode)
        return []

    try:
        prev_script = load_script(project_id, prev_episode)
    except (FileNotFoundError, ValueError, OSError):
        logger.warning("Failed to load previous episode script", exc_info=True)
        return []

    ending_scenes = prev_script.scenes[-ENDING_SCENE_COUNT:]
    logger.info(
        "Loaded %d ending scenes from episode %d", len(ending_scenes), prev_episode
    )
    return ending_scenes


def _get_or_create_story_bible(
    project_id: str,
    genre_id: str | None,
    series: SeriesPlan | None = None,
) -> StoryBible:
    story_bible = load_story_bible(project_id)
    if story_bible is None:
        story_bible = create_story_bible(project_id)
        story_bible.genre = genre_id
        if series and series.face_slaps:
            story_bible.face_slaps = series.face_slaps
        save_story_bible(story_bible, project_id)
    return story_bible


async def _update_story_bible_after_episode(
    story_bible: StoryBible,
    episode_num: int,
    spec: ScriptSpec,
    project_id: str,
) -> None:
    bible_ctx = BibleUpdaterContext(
        script=spec,
        story_bible=story_bible,
        episode_num=episode_num,
    )
    analysis = await analyze_episode(bible_ctx)
    update_story_bible(story_bible, episode_num, analysis)
    save_story_bible(story_bible, project_id)


async def generate_serial_episode(
    project_id: str,
    episode_num: int,
    user_prompt: str | None = None,
) -> Script:
    logger.info("Generating episode %d for project: %s", episode_num, project_id)

    project = load_project(project_id)
    series = load_series(project_id)

    if series is None:
        msg = f"No series plan found for project: {project_id}"
        raise ValueError(msg)

    group: Group = load_group(project.group)

    episode = next((e for e in series.episodes if e.number == episode_num), None)
    if episode is None:
        msg = f"Episode {episode_num} not found in series plan"
        raise ValueError(msg)

    story_bible = _get_or_create_story_bible(project_id, series.genre, series)
    genre = get_genre(series.genre) if series.genre else None

    guest_characters = _get_episode_guests(episode, series.guest_characters)
    previous_events = _get_previous_events(series.episodes, episode_num)
    previous_ending = _get_previous_ending(project_id, episode_num)

    prompt = user_prompt or f"Generate episode {episode_num}: {episode.title}"

    ctx = ScriptContext(
        group=group,
        mode="serial",
        user_prompt=prompt,
        episode_plan=episode,
        guest_characters=guest_characters,
        previous_events=previous_events,
        previous_ending=previous_ending,
        genre=genre,
        face_slap=story_bible.get_face_slap(episode_num),
        irony_gaps=story_bible.get_active_irony_gaps(),
    )
    spec = await run_script_pipeline(ctx, story_bible=story_bible)

    script = _spec_to_script(
        spec,
        group_id=project.group,
        mode="serial",
        episode_number=episode_num,
        previous_events=[e.purpose for e in series.episodes if e.number < episode_num],
    )

    save_script(script, project_id, episode_num)
    await _update_story_bible_after_episode(story_bible, episode_num, spec, project_id)

    logger.info("Episode %d script saved", episode_num)
    return script


async def generate_standalone_episode(
    project_id: str,
    user_prompt: str,
) -> Script:
    logger.info("Generating standalone script for project: %s", project_id)

    project = load_project(project_id)
    group: Group = load_group(project.group)

    ctx = ScriptContext(
        group=group,
        mode="standalone",
        user_prompt=user_prompt,
    )
    spec = await run_script_pipeline(ctx)

    script = _spec_to_script(
        spec,
        group_id=project.group,
        mode="standalone",
    )

    save_script(script, project_id)
    logger.info("Standalone script saved")

    return script


def read_prompt_file(prompt_path: Path) -> str:
    logger.debug("Reading prompt file: %s", prompt_path)

    content = prompt_path.read_text().strip()
    logger.info("Prompt loaded: %d characters", len(content))

    return content
