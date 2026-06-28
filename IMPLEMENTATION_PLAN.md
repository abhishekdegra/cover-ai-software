# Implementation Plan

## Product Pivot

The previous chapter roadmap should stop. The product is not a CAD, measurement, or engineering tool. The MVP should optimize for one user outcome:

Upload phone references and a cover design, preview the design on a realistic case, approve or regenerate, then export 10-15 marketplace-ready images.

## Current Codebase Audit

### Reusable

- `main.py`
  - Keep as the thin desktop entrypoint.

- `config/settings.py`
  - Keep environment loading and runtime paths.
  - Extend later with API keys, provider selection, output count, and image size.

- `src/core/logger.py`
  - Keep loguru setup.
  - Later add provider/job context.

- `src/services/file_service.py`
  - Keep image extension and basic image validation.

- `src/widgets/image_list_widget.py`
  - Keep for uploaded phone thumbnails.

- `src/vision/models.py`
  - Reuse `PhoneView`, `PhoneSession`, and `StoredImage`.
  - Simplify the product language from "vision intelligence" to "phone reference session".

- `src/vision/image_processor.py`
  - Keep validation, EXIF correction, RGB normalization, resize, thumbnail generation, and source copies.

- `src/vision/session_manager.py`
  - Keep UUID sessions and per-session folders.
  - Add schema version and generation output manifest later.

- `src/vision/engine.py`
  - Keep as the phone-reference ingestion service.

- `src/ui/main_window.py`
  - Keep only as a temporary MVP shell.
  - Do not add more business logic to it.

### Unnecessary For MVP

- `src/geometry/`
  - Not needed for the new product direction.
  - Keep it in the repo for now, but do not build on it.
  - The MVP does not need contours, corners, flash detection, speaker detection, port detection, or thickness estimation.

- `PROJECT_AUDIT.md`
  - Keep as historical architecture context.

### Risky If Extended

- `src/models/app_state.py`
  - Currently mixes session, cover design, and geometry state.
  - For MVP, add minimal generation state only if necessary.

- `src/ui/main_window.py`
  - Already too large. Use it as a shell and extract new workflow UI into small panels before adding provider calls.

## MVP Scope

### User Flow

1. User creates or opens a session.
2. User uploads 3-5 phone images.
3. User uploads one cover design image.
4. App prepares reference assets:
   - normalized phone images
   - normalized cover design
   - low-res preview composite
   - prompt context
5. AI generates 1 interactive preview image.
6. User approves or regenerates preview.
7. App generates 10-15 final marketplace images.
8. App shows gallery.
9. User downloads all generated images as a ZIP.

## Shortest Path To Production-Ready MVP

### Phase 1: Stabilize Existing App Shell

Goal: Preserve current app while removing product confusion.

Tasks:
- Keep phone uploads and design upload.
- Rename UI text away from "Chapter" language.
- Hide or disable Geometry Analysis for MVP.
- Add one clear primary action: `Generate Preview`.
- Add output gallery area.
- Add ZIP export button, initially disabled.

No model provider work yet.

### Phase 2: Add MVP Domain Models

Create:

- `src/mvp/models.py`
  - `CoverDesign`
  - `GenerationSession`
  - `PreviewResult`
  - `MarketplaceImage`
  - `GenerationManifest`

- `src/mvp/workflow.py`
  - owns end-to-end MVP state transitions
  - called by UI
  - keeps provider code out of `MainWindow`

- `src/mvp/assets.py`
  - prepares normalized phone references and cover design
  - creates provider-safe temp payloads

### Phase 3: Add AI Provider Boundary

Create:

- `src/ai/provider.py`
  - abstract interface:
    - `analyze_phone_references(...)`
    - `generate_preview(...)`
    - `generate_marketplace_batch(...)`

- `src/ai/providers/openai_provider.py`
- `src/ai/providers/gemini_provider.py`
- `src/ai/providers/bfl_provider.py`

Only implement one default provider first, but design the interface to swap providers.

### Phase 4: Preview Generation

Goal: generate one high-quality image that proves the design placement and phone-cover realism.

Inputs:
- 3-5 phone references
- cover design
- prompt template
- optional user notes

Output:
- one preview image in `temp/phone_sessions/<id>/preview/`
- preview metadata JSON

UI:
- show preview
- buttons:
  - `Approve`
  - `Regenerate`
  - `Edit Prompt`

### Phase 5: Final Batch Generation

Generate 10-15 images after preview approval.

Required shot types:
- front hero shot
- angled hero shot
- side angle
- close-up texture shot
- lifestyle desk shot
- hand-held shot
- flat-lay shot
- marketplace white-background shot
- social square shot
- vertical marketplace shot

Store:
- `output/<session_id>/images/*.png`
- `output/<session_id>/manifest.json`
- `output/<session_id>/images.zip`

### Phase 6: ZIP Export

Create:

- `src/export/zip_exporter.py`

Responsibilities:
- validate image files exist
- write ZIP
- include manifest
- include prompt/provider metadata

### Phase 7: Minimal Tests

Add tests only around MVP-critical reliability:

- image validation
- session creation
- design upload
- manifest serialization
- provider mock workflow
- ZIP export

## What Not To Build

- Do not build CAD-style geometry.
- Do not build phone thickness estimation.
- Do not build a local ComfyUI integration in the first MVP.
- Do not build a full prompt studio.
- Do not build account management.
- Do not build model training.
- Do not build a backend server unless desktop-only API key handling becomes unacceptable.

## Recommended MVP Milestones

### Milestone 1

Working app with:
- phone upload
- design upload
- session folder
- preview placeholder
- no geometry UI shown

### Milestone 2

Provider abstraction with one real provider and one mock provider.

### Milestone 3

Generate one preview image from phone references and design.

### Milestone 4

Approval/regenerate loop.

### Milestone 5

Generate 10-15 marketplace images.

### Milestone 6

ZIP export and manifest.

## Acceptance Criteria

The MVP is production-ready when:

- A non-technical user can complete the full workflow without developer help.
- The app never blocks permanently during generation.
- Every generated image is saved with provider metadata.
- Failed generations show actionable errors.
- ZIP export works every time.
- API keys are loaded from `.env`, never hardcoded.
- The workflow works with a mock provider for demos and tests.

