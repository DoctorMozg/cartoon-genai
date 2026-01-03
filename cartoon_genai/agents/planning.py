from __future__ import annotations

import logging
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_heavy_model
from cartoon_genai.commons.genres import load_genres
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_planning.j2", genres=load_genres())


class CharacterConcept(BaseModel):
    role: str = Field(description="Character role in the story")
    want: str = Field(description="Conscious goal they pursue")
    need: str = Field(description="What they must learn (conflicts with want)")
    relationship_to_others: str = Field(
        description="How they relate to other characters"
    )


class CreativePlan(BaseModel):
    reasoning: str = Field(description="Your thinking process about this story")
    thematic_question: str = Field(
        description="What deeper question does this story explore?"
    )
    thematic_answer: str = Field(description="What perspective does the story take?")
    external_conflict: str = Field(description="What blocks the goal?")
    relational_conflict: str = Field(description="Who can/can't be trusted?")
    internal_conflict: str = Field(description="What blocks character from themselves?")
    character_concepts: list[CharacterConcept] = Field(
        description="2-4 character concepts"
    )
    location_concepts: list[str] = Field(
        description="Key locations with narrative purpose"
    )
    visual_mood: str = Field(
        description="Visual style, lighting, color palette direction"
    )
    story_mode: str = Field(description="'serial' or 'standalone'")
    recommended_genre: str | None = Field(
        default=None, description="Genre ID from available list, or null"
    )


@cache
def _get_planning_agent() -> Agent[None, CreativePlan]:
    return Agent(
        model=get_heavy_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=CreativePlan,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def create_plan(user_prompt: str) -> CreativePlan:
    logger.info("Creating creative plan for prompt")
    logger.debug("User prompt: %s", user_prompt[:100])

    user_message = render_template("agent_user_planning.j2", user_prompt=user_prompt)
    agent = _get_planning_agent()
    result = await agent.run(user_message)
    plan: CreativePlan = result.output

    logger.info(
        "Plan created: theme=%s, characters=%d, mode=%s, genre=%s",
        plan.thematic_question[:50],
        len(plan.character_concepts),
        plan.story_mode,
        plan.recommended_genre,
    )
    return plan
