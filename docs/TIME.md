# Time spent

- **My own time: about 1 hour.** That covers reading the assignment, choosing the track, directing the agents, deciding on the design review and the full-year test, and checking the results.
- **AI-agent working time: about 2 hours (125 minutes).** The agents logged it from timestamps as each phase started and ended, all on 2026-12-09 (UTC).

## Agent time by part of the project

| Part | When (UTC) | Minutes |
|---|---|---|
| Scoping: probing the API (where the post-game rating trap turned up), then the spec and failing tests | 16:29–16:36 | 7 |
| Data collection (5 tournaments), features, models and evaluation | 16:36–16:54 | 18 |
| Write-up, read-only code review, fixes and packaging | 16:54–17:02 | 9 |
| Design review by the Fable model, its revision, a second review, the merge | 18:30–18:52 | 20 |
| Walk-forward over every 2026 Titled Tuesday: finding the tournaments, the download (41 minutes, 11,136 API requests), code, tests and write-up | 18:36–20:01 | 85 |
| **Total, with overlapping work counted once** | | **125** |

The design review and the start of the full-year download ran at the same time, and they overlap by 13 minutes.

- In the first build, the code was written while the data downloaded.
- In the full-year run, it was written while the much larger download ran.

## How the times were logged

- The raw log is [`timelog.csv`](timelog.csv): one row per phase start or end.
  - The design-review rows come from that side chat's job records.
  - One start time, for the walk-forward code, was missed when it happened. It is taken from the creation time of the phase's first file, `tests/test_rolling.py`, not estimated.
- Between 17:02 and 18:30 no agent work was running.
- My own hour is my estimate. It overlaps the agent time, because I was directing the agents while they worked.

## How AI was used

AI agents did the building, and I directed them (see "How I worked with AI" in the [README](../README.md)).

- **The build.** Claude Code (Claude Opus 5.5) built the pipeline:
  - it probed the API;
  - it wrote the spec and the failing tests first, then the pipeline, the evaluation and these documents;
  - it committed in milestones.
- **Reviews.** Separate agents reviewed the work read-only, twice:
  - **After the first version:** no serious defects, and three minor points, all fixed.
  - **After the design revision:** no serious defects, and the reports reproduced exactly.
  - Both reviews were meant to come from another model family: OpenAI Codex the first time, and Codex or Gemini the second. None of them would start, so Claude Opus reviewed both times.
- **Design review.** I asked for the hardest modelling decisions to go to Claude Fable, the model meant for design problems.
  - It found the Elo baseline handicapped, and with it the regression's apparent gain inflated.
  - I approved its fix, and the headline was revised (commit d3ae907).

All five agent transcripts are in [`transcripts/`](transcripts/README.md).
