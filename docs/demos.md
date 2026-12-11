# Demos

Every recording here was made against the local fake QA Touch, so nothing on screen is a real
account: the domain is `demo`, the project key is `PAY`, and the API lives on `127.0.0.1`.

## A two-minute tour of the CLI

Doctor, a filter, a run created from that filter, the run read back, and the same run driven by pytest. Narration included.

<video controls preload="metadata" width="100%" poster="assets/demos/cli-tour-poster.png">
  <source src="assets/demos/cli-tour.mp4" type="video/mp4">
  <track kind="captions" src="assets/demos/cli-tour.en.vtt" srclang="en" label="English" default>
</video>

What it shows:

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:08 | Terminal window, the line "1. Check the connection" appears, then `pyqatouch doctor` is typed | "One command tells you whether your QA Touch credentials work before a single test runs." |
| 0:08-0:22 | doctor output: domain, api token set, base url, projects visible, round trip, "OK QA Touch answered" | "It shows the domain, confirms the key is set, and makes one real request. If the answer is not OK, nothing else you run will work, and you find out here." |
| 0:22-0:33 | "2. Which cases does tonight's run cover?", then `pyqatouch cases filter ...` typed, then the case list | "Next, the question a nightly run always starts with: which cases go in it. A filter, not a hand-picked list." |
| 0:33-0:46 | "3. Create the run from that filter", the long `flows create-run` command is typed, then the created run key | "One command turns that filter into a real run, with an assignee and a milestone, because QA Touch will not accept a run without them." |
| 0:46-0:54 | "4. Read the run back", `flows report` output with the counts and pass rate | "And the same client reads it back, so you never have to open the browser to know what happened." |
| 0:54-1:08 | "5. The same run, driven by pytest", `pytest.ini` printed, `pytest` typed, the plugin's push line, then `runs results` | "From here it is ordinary pytest. The plugin reads the run from pytest.ini, pushes one result per marked test, and prints the pass rate when the session ends." |

## The guided tour, no account needed

`pyqatouch demo` against the local fake: projects, cases, a run, a red gate and a green one, JUnit in and out, the async client.

<video controls preload="metadata" width="100%">
  <source src="assets/demos/pyqatouch-demo.mp4" type="video/mp4">
  
</video>

What it shows:

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:10 | The tour starts, `doctor` runs against the fake, the connection lines print | "Everything you are about to see runs on your own machine. No account, no key, nothing leaves the laptop." |
| 0:10-0:24 | Projects and cases list, then a filter narrows the cases | "The client speaks the whole API: projects, cases, modules, releases, runs, results, defects. And it filters, so you can ask for the automation cases tagged smoke instead of naming each one." |
| 0:24-0:40 | A run is created from the filter, then results are pushed | "A run is created from that filter, and results go in by case code. If a case is not in the run, the push fails loudly instead of pretending." |
| 0:40-0:56 | A red run, the gate failing, then the same suite fixed and green | "Here is the part that matters in a pipeline: a red run, and the command exiting non-zero so the build stops. Then the fix, and the same gate passing." |
| 0:56-1:10 | A JUnit export, then a JUnit push | "Results come back out as JUnit XML, and a JUnit report goes back in, so the same run can feed a dashboard and a pipeline." |
| 1:10-1:20 | The async client section of the tour | "The async client does all of it without blocking your event loop." |

## The plugin, end to end

The plugin installed into a project, its `pytest.ini`, a session that pushes results, and `--qatouch-fail-on-red`.

<video controls preload="metadata" width="100%" poster="assets/demos/pytest-plugin-demo-poster.png">
  <source src="assets/demos/pytest-plugin-demo.mp4" type="video/mp4">
  
</video>

What it shows:

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:08 | Install of the wheel and the plugin, then `pytest.ini` printed | "The plugin is configuration, not code. A project key, a run key, and the domain and token from your environment." |
| 0:08-0:18 | The test file, with `@pytest.mark.qatouch(TR=1)` visible | "Each test carries the QA Touch case number in its marker: T-R equals one. That is the whole integration." |
| 0:18-0:30 | `pytest` runs, one test fails on purpose, the plugin pushes results and prints the run's pass rate | "pytest runs as usual. When the session ends the plugin pushes every marked result into the run and prints where the run now stands." |
| 0:30-0:40 | `--qatouch-fail-on-red` run, exit status shown | "Add the fail-on-red flag and a red QA Touch run fails the build, so the pipeline and the test management tool cannot disagree." |

## A run from a filter, as a GIF

The same three commands as the quickstart, recorded as a loop, for a README or a slide.

![A run from a filter, as a GIF](assets/demos/filtered-run.gif)

What it shows:

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:12 | `cases filter` with `mode=automation tag=smoke`, the matching cases | "Pick the cases with a filter rather than a list. This asks for the automation cases tagged smoke." |
| 0:12-0:28 | `flows create-run` with the filter, assignee and milestone, the new run key | "The same filter becomes a run in one call. The assignee and the milestone are not optional: QA Touch rejects a run without them." |
| 0:28-0:45 | `flows report` output with counts and pass rate | "Then read the run back for the counts and the pass rate, without opening the browser." |

## Quickstart, as a GIF

Doctor, the project list and a few cases, in twenty seconds.

![Quickstart, as a GIF](assets/demos/quickstart-cli.gif)

What it shows:

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:06 | `pyqatouch doctor` typed, then the connection lines | "One command checks the domain, the key and the round trip." |
| 0:06-0:13 | `pyqatouch projects list`, the project table | "Projects come back as a table; `--json` gives a script the same data." |
| 0:13-0:20 | `pyqatouch cases list --project PAY --limit 4` | "Cases too, with their codes, which are what a marker or a run result refers to." |

## The recordings themselves

The source files, posters, captions and narration scripts are in
[`docs/assets/demos`](https://github.com/MohamedRaslan/pyqatouch/tree/main/docs/assets/demos),
with a README that states the naming and the rules for a new recording.
