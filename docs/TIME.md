# Time spent

> **Draft for Darsh to confirm before submitting.** The build-session table comes from timestamps written to `docs/timelog.csv` as each phase started and ended. None of it was estimated afterwards. Add your own time in the second table.

## Build session (AI-assisted, wall-clock)

| Phase | Start (UTC) | End (UTC) | Minutes |
|---|---|---|---|
| scoping+api-probe | 16:29 | 16:33 | 4 |
| spec+tests | 16:33 | 16:36 | 3 |
| data-collection | 16:36 | 16:53 | 17 |
| features+models | 16:43 | 16:54 | 11 |
| docs+review | 16:54 | 17:01 | 7 |
| packaging | 17:01 | 17:02 | 1 |
| **Elapsed, first start to last end** | 16:29 | 17:02 | **34** |

- Data collection mostly waited on the background download (1,669 API requests, 11 minutes). Features, models and evaluation were written while it ran, so the phase minutes overlap and add up to more than the elapsed time.
- "docs+review" covers the write-up and an independent read-only code review by a second agent. "packaging" covers the time breakdown, the transcript and final checks.

## My own time (Darsh, to fill in)

| Activity | Minutes |
|---|---|
| Reading the brief and choosing the track | _ |
| Reviewing the code, results and write-up | _ |
| Pushing and submitting | _ |

## How AI was used

- **The build.** An AI coding agent (Claude Code, model Claude Opus 5.5) did the work:
  - probed the API and found the post-game rating trap;
  - wrote the spec and the failing tests first, then the pipeline, the evaluation and these documents;
  - committed in milestones.

  The full transcript is in [`transcripts/build-session.md`](transcripts/build-session.md).
- **The review.** A second agent reviewed the code read-only for leakage, logic errors and unsupported claims.
  - It found no serious defects and three minor points. All three were fixed: a missing-start-time edge case, a leakage test for the rating lookup, and three wording corrections.
  - Its report is in the transcript.
  - The review was meant to come from a different model family (OpenAI Codex), but both attempts failed to connect to its service.
- **Human decisions** (Darsh, to fill in): the track, what to change after review, and the final check of the numbers.
