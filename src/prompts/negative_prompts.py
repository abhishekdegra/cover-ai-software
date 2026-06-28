from __future__ import annotations


DEFAULT_NEGATIVE_PROMPTS = [
    "no blur",
    "no watermark",
    "no extra camera",
    "no extra buttons",
    "no distorted design",
    "no duplicate phone",
    "no text",
    "no cropped device",
]


class NegativePromptLibrary:
    def __init__(self, defaults: list[str] | None = None) -> None:
        self.defaults = defaults or DEFAULT_NEGATIVE_PROMPTS

    def build(self, extra_prompts: list[str] | None = None) -> list[str]:
        prompts = [*self.defaults, *(extra_prompts or [])]
        return list(dict.fromkeys(prompt.strip() for prompt in prompts if prompt.strip()))

    def as_text(self, extra_prompts: list[str] | None = None) -> str:
        return ", ".join(self.build(extra_prompts))

