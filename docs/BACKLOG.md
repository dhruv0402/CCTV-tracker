# Backlog

Deferred items and future enhancements are recorded here.

- VMS plug-in panel (FR-21, Could)
- GStreamer `FrameSource` adapter (optional post-MVP)
- Kubernetes / K3s deployment manifests (post-Docker Compose MVP)

## Next investigation workflow improvements

1. Persist cases, evidence pins and review history; verify the same synthetic case survives an API restart and is visible to another worker.
2. Define explicit **identity finding** and **inconclusive closure** outcomes. Require human-verified evidence for an identity finding; require a reason for an inconclusive closure and do not treat it as evidence of absence.
3. Complete the evidence export artifact (downloadable clips and manifest verified against actual media bytes), then smoke-test the complete workflow using synthetic inputs only.

Real footage remains out of scope until access isolation, retention, consent, model readiness and evidence handling are verified.
