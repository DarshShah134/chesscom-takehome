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
| design-review:fable-review | 18:30 | 18:39 | 9 |
| design-review:fable-revision | 18:40 | 18:46 | 7 |
| design-review:second-review | 18:48 | 18:51 | 3 |
| design-review:merge | 18:51 | 18:52 | 1 |
| rolling:discovery+download | 18:36 | 19:55 | 79 |
| rolling:spec+tests+code | 19:15 | 20:00 | 46 |
| rolling:packaging | 20:00 | 20:01 | 1 |
| **Active time (overlaps counted once)** | 16:29 | 20:01 | **125** |

- Data collection mostly waited on the background download (1,669 API requests, 11 minutes). Features, models and evaluation were written while it ran, so the phase minutes overlap and add up to more than the elapsed time.
- "docs+review" covers the write-up and an independent read-only code review by a second agent. "packaging" covers the time breakdown, the transcript and final checks.
- **The rolling phases** (prefix `rolling:`) are the walk-forward evaluation over all of 2026, added after the first version. Its download took 41 minutes (11,136 API requests), and the code was written while it ran.
  - The start of "rolling:spec+tests+code" is the creation time of `tests/test_rolling.py`, the first file of that phase. I forgot to log it when it happened. It comes from the file system, not from an estimate.
  - That phase also covers the rolling write-up.
- Between 17:02 and 18:30 UTC nothing was running, so "active time" counts only the logged phases, with overlaps counted once.
- **The design-review phases** (prefix `design-review:`) ran in a separate side chat, and produced commit d3ae907.
  - In order: the Fable model's review of the Elo baselines, its revision, a second read-only review, and the merge.
  - The start and end times come from that chat's job records and from the commit time of d3ae907.
  - They overlap the start of the rolling download, so the active-time total counts the overlap once.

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
- **The design review.** At Darsh's request, the Fable model reviewed the design in a side chat.
  - It found the Elo baseline handicapped: a constant draw share floored the underdog's chances beyond a gap of about 550 points.
  - It replaced that baseline with a fair one, added Elo with a fitted scale, and revised the headline (commit d3ae907).
  - A second agent (Claude Opus, read-only) reviewed the revision. It found no serious defects and reproduced the reports exactly. Codex and Antigravity were tried for that review from a different model family, and neither started.
- **The walk-forward year.** The full-year test (section 7 of `DECISIONS.md`) then confirmed the rating-scale finding and showed a small but consistent gain from the regression, which revised the headline once more.
- **Human decisions** (Darsh, to fill in): the track (Option A), the public repo, asking for the design review and the walk-forward year, and the final check of the numbers.
