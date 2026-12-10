# Demos

Every demo on this site is recorded from the local fake API (`pyqatouch demo`,
and `scripts/demo_offline.py` for the older captures) so no real domain, token
or customer data ever appears on screen. Media lives in `docs/assets/demos/`; naming and format rules
are in [that folder's README](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/assets/demos/README.md).

Narration is in **English**. The scripts below are the drafts to record from, so
the pages can be finished without rewriting them.

## Status

| demo | media | narration | status |
| --- | --- | --- | --- |
| `quickstart-cli` | `quickstart-cli.gif` | [script](#quickstart-cli) | waiting for the library to be final |
| `offline-demo` | `offline-demo.gif` | [script](#offline-demo) | waiting |
| `filtered-run` | `filtered-run.gif` | [script](#filtered-run) | waiting |
| `cli-tour` | `cli-tour.mp4` | [script](#cli-tour) | waiting |
| `ci-junit` | `ci-junit.mp4` | [script](#ci-junit) | waiting |
| `pyqatouch-demo` | `pyqatouch-demo.mp4` | none, the terminal is the demo | recorded, linked from the README |
| `pytest-plugin-demo` | `pytest-plugin-demo.mp4` + poster | none, the terminal is the demo | recorded, linked from the README |

When a file lands in `docs/assets/demos/`, replace the placeholder block on the
page with the matching snippet.

### GIF

```html
![pyqatouch doctor](assets/demos/quickstart-cli.gif)
```

### Video

```html
<video controls width="100%" preload="metadata"
       poster="assets/demos/cli-tour-poster.png">
  <source src="assets/demos/cli-tour.mp4" type="video/mp4">
  <track kind="captions" src="assets/demos/cli-tour.en.vtt" srclang="en" label="English" default>
  Your browser cannot play this video.
</video>
```

Keep the `.vtt` captions next to the video: the narration text is the same
script, so the captions cost one export.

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
2. `cat examples/pytest-plugin/pytest.ini` — the four `qatouch-*` keys the
   plugin needs, pointing at the fake.
3. `python -m pyqatouch.fake` and `pytest examples/pytest-plugin` — four marked
   tests, a run created from the filter, four results pushed, `75.0%`.
4. `pyqatouch runs results` — the failing case named, the other three passed.
5. `pytest /tmp/demo-green --qatouch-fail-on-red` — the same suite with the
   assertion fixed, `100.0%`, exit `0`.
