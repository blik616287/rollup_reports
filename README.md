# rollup

Weekly Jira status report tool. Queries tickets transitioned to key statuses during a given time period and reports assignee, title, comments, PR/MR links, and labels.

## Quickstart

### 1. Set Jira credentials

All four are required, set via environment variables or CLI flags:

```bash
export JIRA_EMAIL='you@company.com'
export JIRA_API_TOKEN='your-api-token'
export JIRA_DOMAIN='company.atlassian.net'
export PROJECT_KEY='PROJ'
```

To generate a Jira API token, go to https://id.atlassian.com/manage-profile/security/api-tokens.

### 2. Install and run

```bash
pip install .
rollup
```

That's it — this prints the current week's report to your terminal.

## Installation

### From source

```bash
pip install .
```

### Development mode

```bash
make install-dev
```

### Docker

Build the image:

```bash
make docker-build
```

Or directly:

```bash
docker build -t rollup:0.1.0 .
```

## Usage

After installing, the `rollup` command is available in your shell:

```bash
# Current week (Saturday through Sunday, 9-day window)
rollup

# Last 7 days including today
rollup --last-days 7

# Explicit date range
rollup --from 2026-03-01 --to 2026-03-15

# Specific past week (by any date within that week)
rollup --week-of 2026-02-09

# JSON output instead of pretty-print
rollup --json

# Override credentials via CLI flags
rollup --email you@company.com --token xxx --domain company.atlassian.net --project PROJ
```

### Date range options

These are mutually exclusive — pick one:

| Flag | Description |
|------|-------------|
| *(none)* | Current week window (previous Saturday to current Sunday) |
| `--week-of YYYY-MM-DD` | Week window containing the given date |
| `--last-days N` | Last N days including today |
| `--from YYYY-MM-DD --to YYYY-MM-DD` | Explicit start and end dates |

### Docker usage

With environment variables already exported:

```bash
make docker-run ARGS='--last-days 7'
```

Or run the container directly:

```bash
docker run --rm \
  -e JIRA_EMAIL \
  -e JIRA_API_TOKEN \
  -e JIRA_DOMAIN \
  -e PROJECT_KEY \
  rollup:0.1.0 --last-days 7
```

You can pass any CLI flags after the image name:

```bash
# JSON output for the current week
docker run --rm \
  -e JIRA_EMAIL -e JIRA_API_TOKEN -e JIRA_DOMAIN -e PROJECT_KEY \
  rollup:0.1.0 --json

# Explicit date range
docker run --rm \
  -e JIRA_EMAIL -e JIRA_API_TOKEN -e JIRA_DOMAIN -e PROJECT_KEY \
  rollup:0.1.0 --from 2026-03-01 --to 2026-03-15

# Pass credentials inline instead of env vars
docker run --rm rollup:0.1.0 \
  --email you@company.com \
  --token xxx \
  --domain company.atlassian.net \
  --project PROJ \
  --last-days 7
```

### Full end-to-end Docker path

```bash
# 1. Clone and build
git clone <repo-url> && cd rollup
make docker-build

# 2. Set credentials
export JIRA_EMAIL='you@company.com'
export JIRA_API_TOKEN='your-api-token'
export JIRA_DOMAIN='company.atlassian.net'
export PROJECT_KEY='PROJ'

# 3. Run
make docker-run                          # current week
make docker-run ARGS='--last-days 7'     # last 7 days
make docker-run ARGS='--json'            # JSON output
```

## Output

For each ticket transitioned to **In Progress**, **Waiting**, **Blocked**, **In Review**, or **Done** during the reporting period:

- Ticket key and summary
- Assignee
- Labels
- PR/MR links (from Jira dev panel and comment scanning)
- Comments created within the reporting window

Tickets are grouped by status. Use `--json` for machine-readable output.

## Week Window

When no date range flags are provided, the report covers a 9-day window: **previous Saturday** through **current Sunday**, capturing both surrounding weekends.

## Development

```bash
make install-dev   # install in editable mode with test deps
make test          # run tests with pytest
make lint          # run pylint
make check         # lint + test
make build         # build pip package
make clean         # remove build artifacts
```

## License

[MIT](LICENSE) © 2026 Martin Forde <mforde84@gmail.com>, [Blik Labs](https://bliklabs.com).
