# Demos

Every demo here is recorded from the local fake API (`pyqatouch demo`), so no
real domain, token or customer data ever appears on screen. Media lives in
`docs/assets/demos/`; naming and format rules are in
[that folder's README](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/assets/demos/README.md).

Narration is in **English**. The scripts to record from are the files in
`narration/` at the root of the repository, one per video, with the cue for
each beat, and they are the same text the captions should carry.

## Recorded

### Quickstart: doctor, projects, cases

![pyqatouch doctor, then projects and cases](assets/demos/quickstart-cli.gif)

Three commands against the fake: the connection check, the project table, and
the cases in one project. Script: `narration/quickstart-cli.md`.

### A run from a filter, then read back

![cases filter, create-run, report](assets/demos/filtered-run.gif)

The filter, the run created from it with an assignee and a milestone, and the
report that comes back. Script: `narration/filtered-run.md`.

### The CLI tour, with narration

<video controls width="100%" preload="metadata"
       poster="assets/demos/cli-tour-poster.png">
  <source src="assets/demos/cli-tour.mp4" type="video/mp4">
  <track kind="captions" src="assets/demos/cli-tour.en.vtt" srclang="en" label="English" default>
  Your browser cannot play this video.
</video>

Doctor, a filtered run, and the same run driven by pytest. 68 seconds, with a
narrated audio track and English captions. Script: `narration/cli-tour.md`.

### pytest pushing into a run

<video controls width="100%" preload="metadata"
       poster="assets/demos/pytest-plugin-demo-poster.png">
  <source src="assets/demos/pytest-plugin-demo.mp4" type="video/mp4">
  Your browser cannot play this video.
</video>

Four marked tests, a run created from the filter, four results pushed, one
failing on purpose, then the same suite green with `--qatouch-fail-on-red`.
Script: `narration/pytest-plugin-demo.md`.

### The whole tour, with no account

<video controls width="100%" preload="metadata">
  <source src="assets/demos/pyqatouch-demo.mp4" type="video/mp4">
  Your browser cannot play this video.
</video>

`pyqatouch demo` end to end: the connection, the filter, a run, a red gate, a
green gate, JUnit in and out, and the async client. Script:
`narration/pyqatouch-demo.md`.

## Not recorded yet

| demo | media | status |
| --- | --- | --- |
| `offline-demo` | `offline-demo.gif` | script drafted below |
| `ci-junit` | `ci-junit.mp4` | needs a real CI log, so it waits for the repository to be public |

## Scripts

### quickstart-cli

*Terminal, 20 seconds, English.*

1. `export QATOUCH_DOMAIN=acme` and `export QATOUCH_API_TOKEN=...` (blurred).
2. `pyqatouch doctor` — "One call tells you the domain, the token and the round
   trip are fine."
3. `pyqatouch projects list` — "Projects come back as a table; `--json` gives
   the same data to a script."

### offline-demo

*Terminal, 45 seconds, English.*

1. `uv run python scripts/demo_offline.py`.
2. "This starts a local fake of the QA Touch API, then runs the real CLI
   against it."
3. Show `projects list`, a `--dry-run` write, and the request the client made.
4. "No credentials, no network, and the exact requests are printed."

### filtered-run

*Terminal, 60 seconds, English.*

1. `pyqatouch cases filter --project Payments --filter "mode=automation tag=smoke"`.
2. "The filter is sent to the API where it can be, and applied locally where it
   cannot."
3. `pyqatouch flows create-run ... --dry-run` — "Nothing is sent; this is the
   endpoint, the payload and the exact case keys."
4. Drop `--dry-run` — "One call creates the run."

### cli-tour

*Screen recording with a soft highlight box, 2 minutes, English.*

1. `--help`, then the command groups.
2. `doctor`.
3. `cases filter` and `flows create-run --dry-run`.
4. `flows push-junit` with a report.
5. `flows report`, exit code `1` on a red run.

### ci-junit

*Screen recording, 90 seconds, English.*

1. The GitHub Actions workflow from [CI and JUnit](ci.md).
2. The job log where the push happens.
3. QA Touch open on the new run, with the results filled in.

### pytest-plugin-demo

*Terminal, 41 seconds, English, no narration.*

1. `uv build` — "The wheel comes from uv, and the plugin installs from that
   wheel, not from the source tree."
2. `cat examples/pytest-plugin/pytest.ini` — every `qatouch-*` key the plugin
   needs, assignee and milestone included, pointing at the fake.
3. `python -m pyqatouch.fake` and `pytest examples/pytest-plugin` — four marked
   tests, a run created from the filter, four results pushed, `75.0%`.
4. `pyqatouch runs results` — the failing case named, the other three passed.
5. `pytest /tmp/demo-green --qatouch-fail-on-red` — the same suite with the
   assertion fixed, `100.0%`, exit `0`.
