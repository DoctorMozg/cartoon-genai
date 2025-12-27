from __future__ import annotations

from cartoon_genai.sfx.schemas import SoundEffect

DEFAULT_EFFECTS: list[SoundEffect] = [
    # Explosion style
    SoundEffect(id="boom", prompt="explosive boom, debris", style="explosion"),
    SoundEffect(id="kaboom", prompt="massive explosion, impact", style="explosion"),
    SoundEffect(id="crash", prompt="loud crash, breaking", style="explosion"),
    SoundEffect(id="bang", prompt="gunshot bang, sharp", style="explosion"),
    SoundEffect(id="blam", prompt="explosive blam, sudden", style="explosion"),
    # Impact style
    SoundEffect(id="thud", prompt="heavy thud, body hitting ground", style="impact"),
    SoundEffect(id="wham", prompt="powerful impact, collision", style="impact"),
    SoundEffect(id="pow", prompt="punch impact, fighting", style="impact"),
    SoundEffect(id="smash", prompt="glass smashing, breaking", style="impact"),
    SoundEffect(id="crunch", prompt="bone crunch, crushing", style="impact"),
    # Whoosh style
    SoundEffect(id="swoosh", prompt="fast movement swoosh", style="whoosh"),
    SoundEffect(id="whoosh", prompt="air rushing, wind", style="whoosh"),
    SoundEffect(id="zoom", prompt="fast zoom, speed", style="whoosh"),
    # Scream style
    SoundEffect(id="aaah", prompt="scream of terror", style="scream"),
    SoundEffect(id="nooo", prompt="desperate scream no", style="scream"),
    # Electric style
    SoundEffect(id="bzzt", prompt="electric buzz, sparks", style="electric"),
    SoundEffect(id="zap", prompt="electric zap, shock", style="electric"),
    SoundEffect(id="crackle", prompt="electric crackle, energy", style="electric"),
    # Splash style
    SoundEffect(id="splash", prompt="water splash, liquid", style="splash"),
    SoundEffect(id="splat", prompt="wet splat, impact", style="splash"),
    SoundEffect(id="drip", prompt="water dripping, drops", style="splash"),
    # Crack style
    SoundEffect(id="crack", prompt="wood cracking, breaking", style="crack"),
    SoundEffect(id="snap", prompt="twig snapping, sharp break", style="crack"),
    # Thud style
    SoundEffect(id="thump", prompt="heavy thump, footstep", style="thud"),
    SoundEffect(id="clunk", prompt="metal clunk, heavy object", style="thud"),
    SoundEffect(id="stomp", prompt="boot stomp, heavy footstep", style="thud"),
    # Creak style
    SoundEffect(id="creak", prompt="door creaking, wood", style="creak"),
    SoundEffect(id="squeak", prompt="metal squeaking, hinge", style="creak"),
    SoundEffect(id="groan", prompt="structure groaning, stress", style="creak"),
    # Ambient style
    SoundEffect(id="wind", prompt="wind blowing, atmospheric", style="ambient"),
    SoundEffect(id="rain", prompt="rain falling, water", style="ambient"),
    SoundEffect(id="thunder", prompt="distant thunder, rumble", style="ambient"),
    # Additional common effects
    SoundEffect(id="clink", prompt="glass clinking, metal", style="impact"),
    SoundEffect(id="scrape", prompt="metal scraping, harsh", style="impact"),
    SoundEffect(id="rustle", prompt="leaves rustling, movement", style="ambient"),
    SoundEffect(id="growl", prompt="creature growl, menacing", style="scream"),
    SoundEffect(id="whisper", prompt="whispered voice, quiet", style="whisper"),
]


def get_default_effects() -> list[SoundEffect]:
    return [effect.model_copy() for effect in DEFAULT_EFFECTS]
