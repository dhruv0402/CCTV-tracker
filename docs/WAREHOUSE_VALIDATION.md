# Warehouse search: security and investment review

**Decision: no-go for production rollout or an enterprise-wide purchase.** Fund only a
small lab evaluation now, then consider a one-dock, read-only pilot if the gates below
pass. No customer footage, cameras, or networks were used in this review.

## Demonstrated workflow

A local fixed-camera scanner proposes times containing package-shaped motion using
OpenCV background segmentation and rotated contour geometry. It is a classical
computer-vision baseline, not a trained carton classifier and not proof an object is
a shipment. The scanner accepts an already-exported, trusted local recording; it does
not discover cameras, retrieve historical footage from a recorder, or run in the API.
Raw video stays on the workstation. Only metadata optionally goes to the loopback API,
where a site-scoped administrator is required. An approved case displays the interval
as an **unverified candidate**, not as a verdict or verified media.

1. Start the lab per [the warehouse guide](WAREHOUSE_PILOT.md).
2. Scan a fixed-camera constant-frame-rate export with an accurate recorder start time:

   ```sh
   uv run python scripts/search_warehouse_video.py ./sample.avi \
     --started-at 2027-01-02T10:00:00+05:30 \
     --site plant-1 --camera demo-loading-bay --zone loading-bay
   ```

3. Add `--import-local` to post **only** the candidate metadata to the local demo.
   Enter a local admin token when prompted. Site, camera, timestamps and zone are
   supplied by the operator and are not proof of recorder provenance. Identical
   metadata retries do not create duplicate timeline entries. Different input
   times or camera labels are distinct events.
4. Open and approve a case for the corresponding zone and time window, then view
   the timeline. Locate the relevant interval in the original recording
   independently; the product does not yet play, redact or export clips.

The scanner requires initial background warm-up and skips large scene changes.
No candidate is **not** proof nothing happened. Low-contrast edges, occlusion,
scene transitions, even visually identical non-package objects can defeat this
baseline. Input is bounded to supported local files, up to 500 MB and ten minutes;
bad metadata, short clips and reported premature decode failures return errors.
The local operator must establish constant frame rate; the scanner timestamps from
the declared frame rate, not verified per-frame recorder timestamps.

## Reproducible results

Run `uv run python scripts/benchmark_warehouse_search.py`. Fixture files are
generated at run time. There are 48 six-second, 640×360 MJPEG clips across eight
scenes, six seeds each. The separately defined ground truth contains 24 positive
intervals; one predicted window can match each positive at temporal IoU ≥ 0.30.
Extra or unmatched windows count as false positives. The scene confounder
deliberately looks like a package because shape alone cannot disambiguate it.
The rotation regression was fixed and the same suite rerun; the latter is a
regression benchmark, not an untouched holdout or a field result.

| Check | Result |
|---|---:|
| Before rotation fix | 11/24 positives found; 7 unmatched windows (61.1% precision, 45.8% recall) |
| After rotation fix | 17/24 positives found; 7 unmatched windows (70.8% precision and recall) |
| Rotated boxes | 0/6 before, 6/6 after |
| Remaining errors | 6 low-contrast misses, 1 occlusion miss, 6 lookalike false alarms and 1 unmatched occlusion window |
| Speed on the 48 clips | Median 341 ms; p95 618 ms per six-second clip; 16× aggregate real-time |
| Separate 720p stress clip | 60 seconds scanned in 6.91 seconds, 960 frames decoded |

Timing was measured with one OpenCV thread on an x86-64 cloud host reporting AMD
EPYC 7763. It includes local decoding and detection, not case review, upload, or
recorder retrieval. Field speed and positive predictive value at a real event
prevalence are unknown.

Local unit/integration tests, a frontend production build, and a browser run from
offline scanning and metadata import through login, approval and timeline were
used. PostgreSQL trigger tests require a running PostgreSQL instance; no claim of
multi-worker, real-recorder, or network failover validation is made.

## Decision gates before trust is earned

| Area | What was validated | Release gate |
|---|---|---|
| Speed | Single-process file decode + scan, without human review | On one target recorder, measure time from opening a case to the first correct clip, including retrieval and review, against manual scrubbing. Aim for at least 2× faster on a predeclared workload; measure p95 and concurrent load. |
| Accuracy | Synthetic interval precision/recall and known distractors | Use a separately labeled held-out set from the site, including empty periods, low light, occlusion, and other cargo. Agree thresholds with the customer before testing (starting targets: ≥95% event recall and ≥85% candidate precision); report sample sizes, failure modes, uncertainty and false clips per hour. |
| Reliability | Invalid inputs fail, repeat metadata does not duplicate events, and a synthetic browser case works | Persist case and review state; prove recovery across restart and worker replacement. Test missing clips, delayed/malformed timestamps, recorder outages, and retry/recovery at the intended load. |
| Evidence and privacy | No biometric path in warehouse mode; local metadata only | Implement actual clip retrieval, verified timestamps, fail-closed redaction, and a package whose manifest covers the delivered bytes. Prove footage access, retention, deletion and recorder non-interference. |
| Auth and security | Current server-side roles/site scope, short sessions and authorization tests | Customer MFA/SSO, HTTPS, centrally managed session revocation/rate limits, network segmentation, deployment secrets, tenant isolation and independent security testing. No public exposure before sign-off. |

No deployment, commercial accuracy, human-review speedup, or protection from all
attacks is inferred from this lab. Case storage is currently process-local even
when a PostgreSQL case repository is constructed. The older biometric export
path is not part of the warehouse release and is not evidence of working media export.
