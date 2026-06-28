# AI Provider Recommendation

## Recommendation

Use a provider abstraction, but start the MVP with:

**Primary MVP provider: Gemini 3.1 Flash Image or Gemini 3 Pro Image**

**Secondary/quality provider: Black Forest Labs FLUX.2**

**Fallback/general provider: OpenAI GPT Image**

Do not start with local ComfyUI for MVP.

## Why Gemini First

This product needs multi-image understanding and generation:

- 3-5 phone references
- 1 cover design
- realistic marketplace compositions
- iterative preview/regenerate loop
- batches of 10-15 images

Google's Gemini image docs describe Gemini 3 image models as image generation and editing models for complex multi-turn creation and modification tasks. They also document high-resolution outputs, reference-image workflows, and model guidance that positions Gemini 3.1 Flash Image as the balanced default and Gemini 3 Pro Image for professional asset production.

Relevant source:
- Google Gemini image generation docs: https://ai.google.dev/gemini-api/docs/image-generation

Key cited points from current docs:
- Gemini 3 image models are described as state-of-the-art generation and editing models for complex workflows.
- Gemini 3.1 Flash Image is positioned for speed/high-volume work.
- Gemini 3 Pro Image is positioned for professional asset production.
- Gemini supports multiple reference images, with documented high-fidelity object reference support.
- Gemini supports 1K, 2K, and 4K output modes depending on model.

## Why FLUX.2 As The Quality/Style Provider

Black Forest Labs positions FLUX.2 as its recommended model family for text-to-image generation and image editing. Their docs describe FLUX.2 as production-grade and capable of multi-reference image editing with photorealistic output and precise control.

Relevant source:
- BFL docs: https://docs.bfl.ai/

Best fit:
- premium photorealistic marketplace shots
- high visual quality
- alternative output style when Gemini results are too generic
- future provider benchmark

Current caveat:
- Direct BFL integration may involve more provider-specific API handling.
- fal.ai or Replicate can be considered later if they provide faster integration for hosted FLUX variants, but the primary recommendation should be based on official BFL capabilities first.

## Why OpenAI As Fallback

OpenAI's image docs describe GPT Image models as capable of using text and image inputs to create or edit images, and the Images/Responses APIs support image analysis and generation workflows.

Relevant source:
- OpenAI Images and Vision docs: https://platform.openai.com/docs/guides/images

Best fit:
- general-purpose fallback
- prompt reasoning
- image understanding
- simpler multimodal app integration if the project already uses OpenAI elsewhere

Current caveat:
- For this specific MVP, product-marketplace consistency across 10-15 images and multiple references is the core challenge. Gemini/FLUX should be tested first against that exact workflow.

## Why Not ComfyUI First

ComfyUI is powerful, but it is not the shortest MVP path.

Problems for this product:
- local GPU setup burden
- workflow graph maintenance
- model download/licensing complexity
- difficult support story for non-technical users
- harder packaging for a desktop MVP
- slower iteration unless the team already has ComfyUI infrastructure

Use ComfyUI later only if:
- cloud API costs are too high
- privacy requires local generation
- the team needs highly custom ControlNet/IP-Adapter workflows
- the team can own GPU deployment

## Why Not fal.ai First

fal.ai can be excellent for fast hosted model access, especially if you want many image models behind one API. But for this MVP, provider choice should optimize output reliability and product fit, not model marketplace breadth.

Use fal.ai if:
- hosted FLUX integration through fal is materially faster than BFL direct
- queueing/latency is better for batch generation
- pricing is better for 10-15 image batches
- their specific FLUX endpoint supports the needed multi-reference workflow

Do not couple the architecture to fal-specific APIs. Wrap it behind `AiImageProvider`.

## Provider Ranking For This MVP

### 1. Gemini 3.1 Flash Image

Use for:
- default preview generation
- batch generation
- lower latency
- high-volume test iterations

Why:
- strong multi-reference direction
- good speed/cost balance
- strong fit for iterative MVP workflow

### 2. Gemini 3 Pro Image

Use for:
- final approved marketplace batch
- premium quality mode
- difficult prompts requiring more reasoning

Why:
- positioned for professional asset production
- supports higher-end generation workflow

### 3. FLUX.2

Use for:
- photorealistic product shots
- provider A/B tests
- high-quality hero images

Why:
- BFL positions it as production-grade generation/editing
- strong photorealism reputation

### 4. OpenAI GPT Image

Use for:
- fallback
- prompt interpretation
- general image edits
- future multimodal assistant flows

Why:
- mature API ecosystem
- strong image understanding and generation documentation

### 5. ComfyUI

Use later, not MVP.

Why:
- powerful but operationally heavy.

## Recommended MVP Provider Strategy

Build this interface:

```text
AiImageProvider
  -> GeminiProvider
  -> BflProvider
  -> OpenAiProvider
  -> MockProvider
```

Set `.env`:

```text
AI_PROVIDER=gemini
GEMINI_API_KEY=
BFL_API_KEY=
OPENAI_API_KEY=
AI_PREVIEW_MODEL=gemini-3.1-flash-image
AI_FINAL_MODEL=gemini-3-pro-image
AI_OUTPUT_COUNT=12
```

## MVP Prompt Strategy

Use structured prompts with:

- phone reference instructions
- cover design placement instructions
- realism constraints
- marketplace shot type
- background/lighting style
- hard prohibitions
- output dimensions

Example shot types:
- white-background marketplace hero
- angled glossy case render
- hand-held lifestyle photo
- desk lifestyle photo
- macro texture close-up
- packaging-style hero shot

## Provider Evaluation Test

Before implementation, run a manual bake-off with the same assets:

- 5 phone images
- 1 cover design
- 5 prompts
- 3 providers
- 3 attempts per provider

Score each output:

- phone realism
- case realism
- design preservation
- design alignment
- marketplace suitability
- artifact rate
- speed
- cost

Do not pick a final provider without this bake-off.

## Final CTO Recommendation

For the shortest production-ready MVP:

1. Build provider abstraction.
2. Implement `MockProvider` first.
3. Implement `GeminiProvider` first for real generation.
4. Add `BflProvider` only after the workflow works.
5. Keep OpenAI as fallback/general provider.
6. Avoid ComfyUI until there is real usage, cost pressure, or privacy pressure.

