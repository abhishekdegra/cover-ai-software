# Project Architecture Audit

## Executive Summary

The project is functional and has a clear chapter-based evolution: desktop UI, upload/session workflow, vision normalization, and geometry extraction. The codebase is small enough to remain understandable, and the vision and geometry packages are directionally correct: they are separated from rendering and do not call AI APIs.

However, the architecture is not ready for AI rendering yet. The current system lacks stable contracts, automated tests, background execution, calibration strategy, dataset validation, and a rendering-ready domain boundary. The UI is carrying too much orchestration responsibility, and the core data models are beginning to couple layers together.

## 1. Architecture Score

**7/10**

Strengths:
- Clear top-level package separation: `ui`, `vision`, `geometry`, `services`, `models`, `core`.
- `src/vision` and `src/geometry` are separate from rendering/generation concerns.
- Engines use constructor injection for most internal services.
- Runtime output is isolated under `temp/phone_sessions`, `output`, and `logs`.

Weaknesses:
- `MainWindow` is both UI and application controller.
- `AppState` imports both vision and geometry models, creating a central coupling point.
- No formal application/service layer between UI and domain engines.
- No stable rendering contract beyond raw `geometry.json`.

## 2. Code Quality Score

**7/10**

Strengths:
- Good use of dataclasses for session and geometry data.
- Most modules are short and readable.
- Type hints are present throughout.
- No obvious circular imports in the current graph.

Weaknesses:
- Heavy use of `dict[str, Any]` for analysis/metadata weakens type safety.
- Duplicate JSON-safe serialization logic exists in `SessionManager` and `GeometrySerializer`.
- CV thresholds and confidence weights are hardcoded in detectors.
- Error handling is inconsistent: some invalid states raise `ValueError`, others return low-confidence detections.
- No unit tests or golden sample tests exist.

## 3. Scalability Score

**5.5/10**

The code will scale for prototype chapters, but not yet for production AI rendering.

Primary limits:
- Synchronous image processing runs on the UI thread.
- `MainWindow` will become unmaintainable if Chapter 4 adds rendering orchestration there.
- Session storage has no versioning, schema migration, or cleanup policy.
- Geometry confidence is heuristic and uncalibrated.
- There is no abstraction for future render jobs, render inputs, asset manifests, or pipeline state.

## 4. Maintainability Score

**6.5/10**

The current project is maintainable because it is small, not because its boundaries are fully mature.

Good signs:
- Chapter-specific packages are easy to find.
- Most class names are direct and understandable.
- Engines are injectable and unit-testable in principle.

Maintenance risks:
- UI labels, workflow state, validation, session creation, upload handling, and geometry execution all live in `MainWindow`.
- Adding Chapter 4 directly to the UI would create a large controller object.
- There is no formal interface/protocol for vision or geometry engines.
- No tests guard Chapter 1/2/3 behavior against regressions.

## 5. Technical Debt

1. **UI orchestration debt**
   - `src/ui/main_window.py` owns layout, state transitions, file dialogs, vision calls, geometry calls, status messages, and validation.

2. **State coupling debt**
   - `AppState` imports `PhoneSession` and `DeviceGeometry`, coupling shared app state to lower-level domain packages.

3. **Serialization duplication**
   - `SessionManager._json_safe` and `GeometrySerializer._json_safe` duplicate the same recursive serialization pattern.

4. **Uncalibrated CV heuristics**
   - Confidence values are useful placeholders, but not production-grade confidence measures.

5. **No test suite**
   - There are no automated tests for upload behavior, metadata schema, detector behavior, geometry JSON schema, or launch smoke tests.

6. **No schema/version metadata**
   - `metadata.json` and `geometry.json` lack explicit schema versions.

7. **No background workers**
   - Vision and geometry currently run synchronously and can freeze the UI on large images.

8. **Mixed typing style**
   - Some modules use modern built-in generics, while others still use `List`, `Dict`, and `Optional`.

9. **Dead/unclear package**
   - `src/config/__init__.py` exists while real config lives in top-level `config/settings.py`.

## 6. Design Problems

### UI Architecture

`MainWindow` is too broad. It should not directly coordinate every application workflow. It currently:
- Creates phone sessions.
- Handles phone upload validation.
- Handles design upload validation.
- Calls `PhoneVisionEngine`.
- Calls `GeometryEngine`.
- Mutates shared state.
- Formats all status messages.
- Manages progress behavior.

This makes Chapter 4 risky because rendering would likely be added to the same class.

### Vision Architecture

Vision is mostly clean, but:
- `VisionAnalyzer` returns unstructured dictionaries.
- Validation is split between `FileService` and image processing.
- Session metadata persistence is embedded in `SessionManager`, but no schema contract exists.
- `SessionManager` imports `VisionResult` but does not use it.

### Geometry Architecture

Geometry is modular, but:
- Detectors expose inconsistent semantics: some return a `Detection`, some return a list, and outline returns `(contour, Detection)`.
- Detector thresholds are not externally configurable.
- Confidence calculation is not explainable enough for downstream rendering decisions.
- `GeometryEngine` depends directly on `PhoneSession`, so geometry is tied to the vision session implementation rather than a neutral normalized-image input contract.

### Configuration

Configuration works for the current app, but:
- CV thresholds are not configurable.
- Confidence threshold is hardcoded in `MainWindow`.
- Runtime path configuration is split between `.env` and implicit values like `PHONE_SESSIONS_DIR = TEMP_DIR / "phone_sessions"`.

### Logging

Logging is functional, but:
- `logger.add(lambda msg: print(msg, end=""))` is not ideal for a desktop app.
- Logs lack structured context such as `session_id`, `view`, and pipeline stage as bound fields.
- No log-level validation exists.

## 7. Future Risks

1. **Chapter 4 will overload the UI**
   - If rendering is added directly to `MainWindow`, the app will become difficult to test and maintain.

2. **Rendering may consume unstable geometry**
   - `geometry.json` exists, but it is not versioned, validated, or calibrated.

3. **False confidence**
   - Current confidence scores are heuristic. They can appear precise while not being robust across real-world photos.

4. **UI freezing**
   - Larger images or future rendering tasks will block the UI without worker threads or task management.

5. **Schema drift**
   - Future chapters may change metadata/geometry fields without migration or compatibility checks.

6. **No regression safety**
   - Without tests, fixing one detector or upload path can silently break another chapter.

7. **Dependency fragility**
   - `PySide6` is pinned below `6.8` due a local runtime issue. That is practical, but it should be documented as a compatibility constraint.

## 8. Recommended Refactoring

Before Chapter 4, perform these refactors:

1. **Introduce an application workflow layer**
   - Example: `src/application/session_controller.py`
   - It should own session creation, phone upload orchestration, geometry analysis, and state updates.

2. **Split `MainWindow` into smaller widgets**
   - `PhoneUploadPanel`
   - `DesignUploadPanel`
   - `ProjectInfoPanel`
   - `GeometryAnalysisPanel`

3. **Create shared serialization utilities**
   - Move recursive dataclass/path/enum serialization into one utility module.

4. **Define JSON schema versions**
   - Add `schema_version` to `metadata.json` and `geometry.json`.

5. **Add typed analysis models**
   - Replace loose `Dict[str, Any]` results with dataclasses for vision analysis.

6. **Create engine protocols/interfaces**
   - UI/application layer should depend on protocols, not concrete engines.

7. **Move thresholds to configuration**
   - Geometry threshold, Canny thresholds, Hough parameters, and confidence threshold should be configurable.

8. **Add background workers**
   - Use Qt worker threads or a small task runner for vision, geometry, and future rendering.

9. **Add automated tests**
   - Smoke tests for app construction.
   - Unit tests for `FileService`, `SessionManager`, serializers, and detectors.
   - Golden-file tests for `metadata.json` and `geometry.json`.

10. **Create a rendering input contract**
    - A future renderer should consume a stable object such as `RenderInputBundle`, not raw UI state.

## 9. Missing Modules

Recommended missing modules before Chapter 4:

- `src/application/`
  - App workflow orchestration.

- `src/ui/panels/`
  - Smaller panel widgets extracted from `MainWindow`.

- `src/common/serialization.py`
  - Shared JSON-safe serialization.

- `src/common/errors.py`
  - Typed domain exceptions.

- `src/common/schemas.py`
  - Schema version constants and validation helpers.

- `src/tasks/`
  - Background task execution and progress reporting.

- `tests/`
  - Unit and workflow test suite.

- `src/rendering/`
  - Not implementation yet, but the package boundary should be planned before Chapter 4 begins.

- `docs/architecture.md`
  - Dependency graph, package responsibilities, and chapter roadmap.

## 10. Is the Project Ready for AI Rendering?

**No.**

The project has enough foundation to start designing the rendering architecture, but it is not ready to implement AI rendering safely.

Reasons:
- The UI is already acting as the workflow controller.
- Geometry output is not schema-versioned or validated.
- Detector confidence values are not production-calibrated.
- There is no background job system.
- There is no typed rendering input bundle.
- There are no tests protecting upload, session, vision, geometry, and serialization behavior.
- Rendering would need stable contracts for assets, geometry, design images, masks, output paths, and errors.

## Dependency Graph Summary

Current high-level dependency flow:

```text
main.py
  -> src.app
    -> config.settings
    -> src.core.logger
    -> src.services.file_service
    -> src.models.app_state
    -> src.vision.engine
    -> src.geometry.geometry_engine
    -> src.ui.main_window

src.ui.main_window
  -> PySide6
  -> AppState
  -> FileService
  -> PhoneVisionEngine
  -> GeometryEngine
  -> PhoneView
  -> ImageListWidget

src.vision.engine
  -> ImageProcessor
  -> VisionAnalyzer
  -> SessionManager
  -> vision models

src.geometry.geometry_engine
  -> geometry detectors
  -> geometry serializer
  -> geometry models
  -> vision models
```

No direct circular import cycle was found in the current source graph.

## Final Recommendation

**Should Chapter 4 begin?**

**NO**

Chapter 4 should not begin yet because rendering will increase architectural pressure in exactly the areas that are currently weakest: UI orchestration, typed contracts, schema stability, background execution, and regression safety.

Before Chapter 4 starts, the project should complete a stabilization/refactoring pass:
- Extract workflow orchestration out of `MainWindow`.
- Add a test suite.
- Add schema versions and validation for session metadata and geometry output.
- Introduce background task execution.
- Define a stable rendering input contract.

Once those are complete, Chapter 4 can begin on a much safer foundation.
