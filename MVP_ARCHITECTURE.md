# MVP Architecture

## Product Architecture Goal

Build the shortest reliable path from uploads to marketplace-ready AI images. Keep the desktop app. Keep reusable session and image-normalization code. Avoid turning the product into a vision/CAD framework.

## Proposed High-Level Architecture

```text
PySide6 UI
  -> MVP Workflow Controller
    -> Session/Image Asset Services
    -> AI Provider Interface
    -> Output Manifest Service
    -> ZIP Exporter
```

## Package Plan

### Keep

```text
config/
src/core/
src/services/
src/widgets/
src/vision/
```

### Add

```text
src/mvp/
src/ai/
src/export/
tests/
```

### Do Not Extend

```text
src/geometry/
```

Keep it dormant. It is not part of the marketplace-image MVP.

## Target Folder Structure

```text
src/
  ai/
    __init__.py
    provider.py
    prompt_builder.py
    providers/
      __init__.py
      mock_provider.py
      openai_provider.py
      gemini_provider.py
      bfl_provider.py

  export/
    __init__.py
    zip_exporter.py

  mvp/
    __init__.py
    models.py
    workflow.py
    assets.py
    manifest.py

  ui/
    main_window.py
    panels/
      phone_upload_panel.py
      design_upload_panel.py
      preview_panel.py
      gallery_panel.py
      status_panel.py

  vision/
    existing ingestion/session modules
```

## Core Runtime Objects

### `PhoneReferenceSession`

Can reuse current `PhoneSession`.

Purpose:
- session ID
- created timestamp
- working folder
- uploaded phone reference images
- normalized phone images
- thumbnails

### `CoverDesign`

New object.

Fields:
- original path
- normalized path
- thumbnail path
- dimensions
- alpha/transparency status
- color profile metadata if available

### `GenerationRequest`

Fields:
- session ID
- phone reference images
- cover design image
- target shot count
- marketplace style preset
- prompt
- provider
- output directory

### `PreviewResult`

Fields:
- preview image path
- provider
- prompt
- status
- seed/request ID if available
- created timestamp

### `MarketplaceImage`

Fields:
- file path
- shot type
- provider
- prompt
- status
- request ID
- dimensions

### `GenerationManifest`

Fields:
- schema version
- session ID
- provider
- source images
- cover design
- preview
- final outputs
- errors
- timestamps

## UI Architecture

### Current Problem

`MainWindow` currently owns too much:
- layout
- upload logic
- session lifecycle
- vision calls
- geometry calls
- status text
- progress state

### MVP Direction

Use `MainWindow` only as a shell:

```text
MainWindow
  -> PhoneUploadPanel
  -> DesignUploadPanel
  -> PreviewPanel
  -> GalleryPanel
  -> StatusPanel
```

Panels emit events. The workflow controller handles product actions.

### MVP UI Layout

Left:
- phone image uploads
- required count indicator: 3 minimum, 5 recommended

Center:
- cover design upload
- generated preview
- approve/regenerate controls

Right:
- workflow status
- provider selected
- image count
- output folder
- ZIP export status

Bottom:
- primary action button:
  - `Generate Preview`
  - then `Generate Marketplace Images`
  - then `Download ZIP`

## Workflow Controller

Create `src/mvp/workflow.py`.

Responsibilities:
- create session
- ingest phone images
- ingest cover design
- build provider request
- call provider
- save preview/final outputs
- update manifest
- call ZIP exporter

The UI should not call AI providers directly.

## AI Provider Boundary

Create `src/ai/provider.py`.

Suggested interface:

```python
class AiImageProvider(Protocol):
    def generate_preview(self, request: GenerationRequest) -> PreviewResult:
        ...

    def generate_marketplace_batch(self, request: GenerationRequest) -> list[MarketplaceImage]:
        ...
```

Add a `MockProvider` first for UI testing.

## Output Structure

```text
output/
  <session_id>/
    preview/
      preview.png
      preview.json
    images/
      01_hero_front.png
      02_angled_hero.png
      ...
    manifest.json
    images.zip

temp/
  phone_sessions/
    <session_id>/
      source/
      processed/
      thumbnails/
      design/
      provider_payload/
```

## Reuse Strategy

### Phone uploads

Reuse:
- `PhoneView`
- `PhoneSession`
- `ImageProcessor`
- `SessionManager`
- `PhoneVisionEngine`

Change language:
- Think of it as "phone reference ingestion", not "phone intelligence".

### Cover design upload

Current design upload only stores raw `cover_image`.

Add:
- design normalization
- thumbnail
- transparent PNG support
- validation that file is useful for printing/compositing

### Geometry

Do not delete. Do not extend. Hide from MVP UI unless needed later.

The AI provider can infer phone shape from references better than the current heuristic geometry module. For MVP, geometry is optional and should not block generation.

## Data Contracts

Add schema versions:

- `session_metadata_v1`
- `generation_manifest_v1`
- `preview_result_v1`

This is more important than expanding CV.

## Background Work

Generation must not run on the UI thread.

Minimum MVP approach:
- use Qt worker thread for provider calls
- emit progress events
- allow cancel/retry later

Avoid building a large task framework before product-market validation.

## Security

- API keys in `.env`.
- Never write API keys to logs.
- Avoid uploading user files anywhere except chosen AI provider.
- Store provider request IDs, not secrets.

## MVP Technical Stack

Desktop:
- PySide6
- Pillow
- OpenCV only for preprocessing/validation

AI:
- provider adapter interface
- one default cloud provider
- one mock provider

Export:
- Python `zipfile`
- JSON manifest

Testing:
- pytest
- mock provider
- small generated sample images

## Production Readiness Checklist

- App starts cleanly.
- Uploads are validated.
- Minimum 3 phone images enforced.
- Cover design required.
- Provider can be configured from `.env`.
- Preview generation has loading/error states.
- Regenerate works.
- Approved preview is tracked.
- Batch generation creates 10-15 images.
- ZIP contains all final images and manifest.
- No UI freeze during generation.
- Mock provider test workflow passes.

