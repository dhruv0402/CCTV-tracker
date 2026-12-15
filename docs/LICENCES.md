# Model and Dependency Licences

Every AI model used in Siona Trace must be recorded here with its licence status before use.
Research-only models are **NOT FOR COMMERCIAL USE** and must be replaced behind their adapter interface before any client deployment.

| Component | Model / Package | Licence | Commercial Use Cleared? | Notes |
|---|---|---|---|---|
| Face Detector | InsightFace `buffalo_l` (`det_10g.onnx` / SCRFD) | InsightFace Non-Commercial | **NO — NOT FOR COMMERCIAL USE** | Dev/testing only; swap via `FaceDetector` |
| Face Embedder | InsightFace `buffalo_l` (`w600k_r50.onnx` / ArcFace) | InsightFace Non-Commercial | **NO — NOT FOR COMMERCIAL USE** | Dev/testing only; swap via `FaceEmbedder` |
| Body Embedder | OSNet (TBD) | - | NO | Behind `BodyEmbedder` interface |
| Liveness | MiniFASNet (TBD) | - | NO | Behind `LivenessChecker` interface |
