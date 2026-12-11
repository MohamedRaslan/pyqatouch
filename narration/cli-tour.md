# cli-tour.mp4

Duration: 50 seconds exactly, six beats of 6, 8, 8, 10, 8 and 10. Voice: calm, unhurried, one thought per beat.
Nothing on screen is a mock: every line is real output from a local fake QA
Touch at 127.0.0.1, so no customer data appears.

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:06 | Terminal window, the line "1. Check the connection" appears, then `pyqatouch doctor` is typed | "One command tells you whether your QA Touch credentials work before a single test runs." |
| 0:06-0:14 | doctor output: domain, api token set, base url, projects visible, round trip, "OK QA Touch answered" | "It shows the domain, confirms the key is set, and makes one real request. If the answer is not OK, nothing else you run will work, and you find out here." |
| 0:14-0:22 | "2. Which cases does tonight's run cover?", then `pyqatouch cases filter ...` typed, then the case list | "Next, the question a nightly run always starts with: which cases go in it. A filter, not a hand-picked list." |
| 0:22-0:32 | "3. Create the run from that filter", the long `flows create-run` command is typed, then the created run key | "One command turns that filter into a real run, with an assignee and a milestone, because QA Touch will not accept a run without them." |
| 0:32-0:40 | "4. Read the run back", `flows report` output with the counts and pass rate | "And the same client reads it back, so you never have to open the browser to know what happened." |
| 0:40-0:50 | "5. The same run, driven by pytest", `pytest.ini` printed, `pytest` typed, the plugin's push line, then `runs results` | "From here it is ordinary pytest. The plugin reads the run from pytest.ini, pushes one result per marked test, and prints the pass rate when the session ends." |

Pronunciation: QA Touch is "cue-ay touch". pyqatouch is "pie-cue-ay-touch".
