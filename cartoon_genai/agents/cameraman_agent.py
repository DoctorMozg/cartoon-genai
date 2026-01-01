from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from cartoon_genai.cameraman.schemas import (
    MotionType,
    SceneVisuals,
    ShotType,
    TransitionType,
)
from cartoon_genai.commons.anthropic import basic_anthropic_model
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)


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
    audio_prompt: str = Field(description="Action sounds for the scene")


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
    model = basic_anthropic_model()
    return Agent(
        model=model,
        output_type=SceneVisualsSpec,
        retries=2,
    )


async def generate_scene_visuals(ctx: CameramanContext) -> SceneVisuals:
    logger.info("Generating visuals for scene %d", ctx.scene.id)

    system_prompt = render_template(
        "agent_cameraman.j2",
        group=ctx.group,
        scene=ctx.scene,
        previous_scenes=ctx.previous_scenes,
        next_scenes=ctx.next_scenes,
        guests=ctx.guests,
        previous_visuals=ctx.previous_visuals,
        validation_feedback=ctx.validation_feedback,
    )
    logger.debug("Cameraman prompt length: %d chars", len(system_prompt))

    agent = _get_cameraman_agent()
    result = await agent.run(system_prompt)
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
        audio_prompt=spec.audio_prompt,
    )
