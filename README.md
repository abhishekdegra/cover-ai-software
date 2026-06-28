# AI Phone Cover Generator

A modern desktop application foundation for generating AI-powered phone cover designs.

## Chapter 1

This release includes:
- Responsive PySide6 desktop UI
- Phone image upload flow with thumbnails
- Cover design upload preview
- Project information summary
- Runtime directories creation: `output/`, `temp/`, `logs/`
- Logging with `loguru`
- Environment configuration via `.env`

## Chapter 2

This release adds the Phone Vision Intelligence Engine:
- View-specific phone uploads: front, back, left, right, bottom
- Mandatory back-image readiness check
- UUID-based phone sessions with timestamps
- Session working directories under `temp/phone_sessions/`
- Source image copies, processed RGB images, thumbnail cache, and metadata JSON
- Validation, EXIF orientation correction, resize, RGB normalization, thumbnail generation, storage, analysis, and persistence pipeline

## Chapter 3

This release adds the Computer Vision Geometry Pipeline:
- Geometry extraction from normalized phone session images
- Phone contour, device outline, rounded corner, camera island, and flash detection
- Image-space width/height estimates
- Thickness estimation from side images
- Bottom speaker and charging port region detection
- Side button region detection
- `geometry.json` output stored in each phone session folder
- Geometry Analysis UI with progress and confidence status

## Requirements

- Python 3.12

## Setup

1. Create a virtual environment:

```bash
python -m venv .venv
```

2. Activate it:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env`.

## Run

```bash
python main.py
```

## Notes

The Chapter 3 geometry foundation is complete. Rendering and image generation features are intentionally reserved for future chapters.
