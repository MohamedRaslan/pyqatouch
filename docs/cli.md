# CLI

Installing the package puts two identical entry points on the path:
`pyqatouch` and `qatouch`.

```shell
pyqatouch --help
pyqatouch --version
```

## Global options

Every command accepts the same connection and output flags.

| flag | what it does |
| --- | --- |
| `--profile NAME` | pick a profile from the config file |
| `--domain`, `--api-token`, `--base-url` | override the connection |
| `--rate-limit N` | requests per minute; `0` turns client-side limiting off |
| `--timeout SECONDS` | per request (default 30) |
| `--max-retries N` | retries on 429/5xx (default 2) |
| `--config PATH`, `--env-file PATH` | explicit config file or `.env` |
| `--json` | machine-readable output, nothing else on stdout |
| `--quiet` | drop row counts and the `OK` lines |
| `--no-color` | plain output for logs |
| `-v`, `--verbose` | debug logging |

`--project` accepts a project key **or** a project name; the CLI resolves the
name before it calls anything.

## Exit codes

| code | meaning |
| --- | --- |
| `0` | success (and, for `flows report`, a fully green run) |
| `1` | the API or the run said no (`flows report` on a red run) |
| `2` | bad input: missing credentials, a rejected flag, no such file |
| `130` | interrupted |

## Commands

Every write command takes `--dry-run` and prints exactly what it would send.

![a filter, the run created from it, and the run read back](https://mohamedraslan.github.io/pyqatouch/assets/demos/filtered-run.gif)

### config

| command | what it does |
| --- | --- |
| `config show` | the resolved settings, with the token redacted |
| `config path` | where the config file is |
| `config init` | save a profile, prompting for the token |

### doctor

`pyqatouch doctor` checks the credentials and does one round trip. `--json`
gives you `domain`, `projects`, `latency_ms` and the rate-limit state.

### projects

| command | flags |
| --- | --- |
| `projects list` | |
| `projects count` | |
| `projects get` | `--project` |
| `projects analytics` | `--project` |
| `projects create` | `--name`, `--dry-run` |

### cases

| command | flags |
| --- | --- |
| `cases list` | `--project`, `--module`, `--mode`, `--page`, `--all`, `--max-pages` |
| `cases get` | `--project`, `--case` |
| `cases steps` | `--case` |
| `cases count` | `--project` |
| `cases search` | `--project`, `--query`, `--limit`, `--max-pages` |
| `cases filter` | `--project`, plus every [filter flag](#filter-flags) |
| `cases runs` | `--case` |
| `cases create` | `--project`, `--section`, `--title`, `--description`, `--step` (repeatable), `--steps-file`, `--dry-run` |
| `cases import` | `FILE`, `--project`, `--dry-run` |

### modules, releases, plans

| command | flags |
| --- | --- |
| `modules list` / `modules count` | `--project` |
| `modules create` | `--project`, `--name`, `--parent`, `--dry-run` |
| `releases list` / `releases count` | `--project` |
| `releases create` | `--project`, `--name`, `--dry-run` |
| `plans list` | `--project`, `--name` |
| `plans count` | `--project` |

### runs

| command | flags |
| --- | --- |
| `runs list` | `--project`, `--name`, `--page` |
| `runs get` | `--project`, `--run` |
| `runs count` | `--project` |
| `runs results` | `--project`, `--run`, `--page`, `--all`, `--max-pages` |
| `runs results-for-release` | `--project`, `--release`, `--status` |
| `runs summary` | `--project`, `--run`, `--max-pages` |
| `runs users` | `--project` |
| `runs create` | `--project`, `--name`, `--case` (repeatable), `--module` (repeatable), `--assign-to`, `--release`, `--tags`, `--mode`, `--dry-run` |

### results

| command | flags |
| --- | --- |
| `results update` | `--project`, `--run`, `--result`, `--status`, `--comments`, `--dry-run` |
| `results update-many` | `--project`, `--run`, `--result CASE=STATUS` (repeatable), `--file`, `--identifier`, `--comments`, `--chunk-size`, `--dry-run` |
| `results add` | `--project`, `--run`, `--result`, `--status`, `--comments`, `--time-spent`, `--attachment`, `--dry-run` |
| `results bulk` | `--project`, `--run`, `--status`, `--dry-run` |
| `results steps` | `--project`, `--run`, `--step`, `--status`, `--comments`, `--dry-run` |
| `results history` | `--project`, `--run`, `--result` |

`--identifier` picks the endpoint: `code` (default, `TR` prefix optional),
`tr`, or `key`. `--file` reads a JSON list/object or a CSV of `case,status`.

### defects, requirements, workspaces

| command | flags |
| --- | --- |
| `defects list` / `defects count` | `--project` |
| `defects meta` | none; prints statuses, severities, issue types, environments, priorities |
| `defects create` | `--project`, `--summary`, `--priority`, `--attachment` (repeatable), `--dry-run` |
| `requirements list` / `requirements count` / `requirements documents` | `--project` |
| `requirements create-doc` | `--project`, `--release`, `--title`, `--dry-run` |
| `requirements create` | `--project`, `--document`, `--title`, `--description`, `--dry-run` |
| `workspaces list` | |

### reports

`reports analytics`, `reports modules`, `reports issues`,
`reports requirements`, each with `--project`.

### flows

| command | flags |
| --- | --- |
| `flows create-run` | `--project`, `--name`, `--assign-to`, `--release`, `--tags`, `--dry-run`, plus every [filter flag](#filter-flags) |
| `flows push-junit` | `FILE`, `--project`, `--run`, `--run-name`, `--identifier`, `--comments`, `--chunk-size`, `--assign-to`, `--release`, `--skip-unmatched`, `--dry-run`, plus every filter flag |
| `flows report` | `--project`, `--run`, `--max-pages` |

### junit

`junit push FILE --project KEY --run KEY` with `--identifier`, `--map`,
`--comments`, `--chunk-size`, `--skip-unmatched`, `--dry-run`. Use this when the
run already exists; use `flows push-junit` when it does not.

### statuses

`statuses list` prints the statuses your domain uses, with their numeric ids.

### export

| command | flags |
| --- | --- |
| `export` | `--project`, `--run`, `--out` (`-` for stdout, default `RUN-junit.xml`), `--suite-name`, `--max-pages` |

`export` writes a run as JUnit XML, one `<testsuite>` per module, so a CI
dashboard can show a QA Touch run next to the job that produced it. Each test
case is named after its case code and carries a `qatouch` property, so
`junit push` reads the file back without a `--map`.

```shell
pyqatouch export --project Payments --run vw8Ml --out reports/vw8Ml-junit.xml
pyqatouch export --project Payments --run vw8Ml --out - | head -20
```

### attachments

| command | flags |
| --- | --- |
| `attachments upload` | `--project`, `--file` (repeatable), `--target result|defect|case`, `--run`, `--result`, `--status`, `--comments`, `--time-spent`, `--priority`, `--summary`, `--dry-run` |
| `attachments list` | `--project`, `--run`, `--max-pages` |
| `attachments download` | `URL`, `--out` (directory), `--name` |

QA Touch takes files on two endpoints only: `POST /testRunResults/add/results`
and `POST /defects`. There is no endpoint that attaches a file to a test case
and none that lists or downloads one, so `attachments list` reads the run's
results and collects the references they carry, and `attachments download`
fetches a URL you already have. `--target case` stops with that explanation
instead of pretending.

```shell
pyqatouch attachments upload --project Payments --run vw8Ml --result r1 \
    --status failed --file reports/shot.png
pyqatouch attachments list --project Payments --run vw8Ml
pyqatouch attachments download "https://acme.qatouch.com/files/shot.png" --out evidence
```

## Filter flags

`cases filter`, `flows create-run` and `flows push-junit` share one filter
vocabulary:

| flag | meaning |
| --- | --- |
| `--filter EXPR` | compact form: `module=M1 mode=automation title~checkout tag=smoke limit=25` |
| `--module` | module key or name (repeatable) |
| `--mode` | `automation` or `manual` |
| `--requirement` | requirement key |
| `--title-contains` | substring of the title or description |
| `--tag` | tag the case must carry (repeatable) |
| `--status` | case status to keep (repeatable) |
| `--case` | explicit case key (repeatable) |
| `--limit` | stop after this many cases |
| `--max-pages` | how far to page while filtering (default 20) |

Flags win over the same key inside `--filter`, so a script can set a base
filter and a user can override one field.

## Examples

```shell
# what would go into tonight's automation run?
pyqatouch cases filter --project Payments --filter "mode=automation tag=smoke"

# create the run, look at the plan first
pyqatouch flows create-run --project Payments --name "Nightly" \
    --filter "mode=automation tag=smoke" \
    --assign-to U1 --release R1 --dry-run
pyqatouch flows create-run --project Payments --name "Nightly" \
    --filter "mode=automation tag=smoke" \
    --assign-to U1 --release R1

# push a CI report into a brand new run
pyqatouch flows push-junit reports/junit.xml --project Payments \
    --run-name "Nightly" --filter mode=automation

# gate a pipeline on the result
pyqatouch flows report --project Payments --run vw8Ml

# hand the run to a CI dashboard as JUnit XML
pyqatouch export --project Payments --run vw8Ml --out reports/vw8Ml-junit.xml
```

!!! tip "A tour, if you want one before touching a real instance"
    The repository carries a try-it-out branch with a local fake QA Touch and a
    recorded tour of `doctor`, `cases filter`, `flows create-run` and
    `flows report`. None of it is part of the package you install.
