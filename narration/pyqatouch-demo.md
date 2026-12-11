# pyqatouch-demo.mp4

Duration: about 80 seconds. This is the `pyqatouch demo` tour, which runs with
no account against the local fake. Voice: warm, matter of fact.

| time | on screen | narration |
| --- | --- | --- |
| 0:00-0:10 | The tour starts, `doctor` runs against the fake, the connection lines print | "Everything you are about to see runs on your own machine. No account, no key, nothing leaves the laptop." |
| 0:10-0:24 | Projects and cases list, then a filter narrows the cases | "The client speaks the whole API: projects, cases, modules, releases, runs, results, defects. And it filters, so you can ask for the automation cases tagged smoke instead of naming each one." |
| 0:24-0:40 | A run is created from the filter, then results are pushed | "A run is created from that filter, and results go in by case code. If a case is not in the run, the push fails loudly instead of pretending." |
| 0:40-0:56 | A red run, the gate failing, then the same suite fixed and green | "Here is the part that matters in a pipeline: a red run, and the command exiting non-zero so the build stops. Then the fix, and the same gate passing." |
| 0:56-1:10 | A JUnit export, then a JUnit push | "Results come back out as JUnit XML, and a JUnit report goes back in, so the same run can feed a dashboard and a pipeline." |
| 1:10-1:20 | The async client section of the tour | "The async client does all of it without blocking your event loop." |

Pronunciation: JUnit is "jay-unit".
