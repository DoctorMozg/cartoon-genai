from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.cameraman.schemas import (
    MotionType,
    SceneVisuals,
    ShotType,
    TransitionType,
)
from cartoon_genai.commons.anthropic import get_heavy_model
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_cameraman.j2")


class SceneVisualsSpec(BaseModel):
    visual_prompt: str = Field(description="Image generation prompt, 15-20 words")
    shot_type: ShotType = Field(description="Camera framing type")
    motion_type: MotionType = Field(
        default="drift", description="Camera animation type"
    )
    transition: TransitionType = Field(default="cut", description="Scene transition")
    use_char_ref: bool = Field(
        default=False, description="Use character reference for face consistency"
    )
    char_ref_id: str | None = Field(
        default=None, description="Character ID for reference (when use_char_ref=true)"
    )
    char_ref_power: float = Field(
        default=0.55,
        description="Reference strength: 0.55=frontal, 0.35=angles, 0.2=subtle",
    )
    style_weight: float = Field(
        default=0.35,
        description="Style weight: 0.5=strong, 0.35=balanced, 0.2=subtle",
    )
    audio_prompt: str = Field(description="Action sounds for the scene")
    scene_brief: str = Field(
        default="",
        description="~200 word context: character, location, intent, mood, must-haves",
    )


@dataclass
class ValidationFeedback:
    score: str
    issues: list[str]
    previous_prompt: str


@dataclass
class CameramanContext:
    group: Group
    scene: ScriptScene
    previous_scenes: list[ScriptScene] = field(default_factory=list)
    next_scenes: list[ScriptScene] = field(default_factory=list)
    guests: list[GuestCharacter] = field(default_factory=list)
    previous_visuals: list[SceneVisuals] = field(default_factory=list)
    validation_feedback: ValidationFeedback | None = None


@cache
def _get_cameraman_agent() -> Agent[None, SceneVisualsSpec]:
    return Agent(
        model=get_heavy_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=SceneVisualsSpec,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def generate_scene_visuals(ctx: CameramanContext) -> SceneVisuals:
    logger.info("Generating visuals for scene %d", ctx.scene.id)

    user_prompt = render_template(
        "agent_user_cameraman.j2",
        group=ctx.group,
        scene=ctx.scene,
        previous_scenes=ctx.previous_scenes,
        next_scenes=ctx.next_scenes,
        guests=ctx.guests,
        previous_visuals=ctx.previous_visuals,
        validation_feedback=ctx.validation_feedback,
    )
    logger.debug("Cameraman user prompt length: %d chars", len(user_prompt))

    agent = _get_cameraman_agent()
    result = await agent.run(user_prompt)
    spec: SceneVisualsSpec = result.output

    logger.info(
        "Scene %d visuals: shot=%s, motion=%s, char_ref=%s",
        ctx.scene.id,
        spec.shot_type,
        spec.motion_type,
        spec.use_char_ref,
    )

    return SceneVisuals(
        scene_id=ctx.scene.id,
        visual_prompt=spec.visual_prompt,
        shot_type=spec.shot_type,
        motion_type=spec.motion_type,
        transition=spec.transition,
        use_char_ref=spec.use_char_ref,
        char_ref_id=spec.char_ref_id,
        char_ref_power=spec.char_ref_power,
        style_weight=spec.style_weight,
        audio_prompt=spec.audio_prompt,
        scene_brief=spec.scene_brief,
    )
