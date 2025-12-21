from __future__ import annotations

import logging

from moviepy import CompositeVideoClip, VideoClip, concatenate_videoclips
from moviepy.video.fx import CrossFadeIn, FadeIn, FadeOut

from cartoon_genai.export.constants import FADE_DURATION, TRANSITION_DURATION
from cartoon_genai.script.schemas import TransitionType

logger = logging.getLogger(__name__)


def apply_transition(
    clip1: VideoClip,
    clip2: VideoClip,
    transition: TransitionType,
) -> VideoClip:
    logger.debug("Applying transition: %s", transition)

    if transition == "cut":
        return concatenate_videoclips([clip1, clip2])

    if transition == "fade":
        clip1_fade = clip1.with_effects([FadeOut(FADE_DURATION)])
        clip2_fade = clip2.with_effects([FadeIn(FADE_DURATION)])
        return concatenate_videoclips([clip1_fade, clip2_fade])

    clip2_delayed = clip2.with_start(clip1.duration - TRANSITION_DURATION)
    clip2_crossfade = clip2_delayed.with_effects([CrossFadeIn(TRANSITION_DURATION)])
    return CompositeVideoClip([clip1, clip2_crossfade])


def assemble_clips(
    clips_with_transitions: list[tuple[VideoClip, TransitionType]],
) -> VideoClip:
    if not clips_with_transitions:
        msg = "No clips to assemble"
        raise ValueError(msg)

    if len(clips_with_transitions) == 1:
        return clips_with_transitions[0][0]

    result = clips_with_transitions[0][0]
    for i in range(1, len(clips_with_transitions)):
        prev_transition = clips_with_transitions[i - 1][1]
        next_clip = clips_with_transitions[i][0]
        result = apply_transition(result, next_clip, prev_transition)

    return result
