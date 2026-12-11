# pytest-plugin-demo.mp4

Duration: about 40 seconds. Voice: quick, confident, one idea per line.

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:08 | Install of the wheel and the plugin, then `pytest.ini` printed | "The plugin is configuration, not code. A project key, a run key, and the domain and token from your environment." |
| 0:08-0:18 | The test file, with `@pytest.mark.qatouch(TR=1)` visible | "Each test carries the QA Touch case number in its marker: T-R equals one. That is the whole integration." |
| 0:18-0:30 | `pytest` runs, one test fails on purpose, the plugin pushes results and prints the run's pass rate | "pytest runs as usual. When the session ends the plugin pushes every marked result into the run and prints where the run now stands." |
| 0:30-0:40 | `--qatouch-fail-on-red` run, exit status shown | "Add the fail-on-red flag and a red QA Touch run fails the build, so the pipeline and the test management tool cannot disagree." |
