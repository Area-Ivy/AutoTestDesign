# AutoTestDesign

AutoTestDesign is a web workbench for the test design process. The frontend uses Vue 3 + Vite, the backend uses Flask, and the core Python package provides the test design workflow. The system calls remote Claude Code skills to generate test documents and test artifacts. The project target application is the Q&A module of `vitorfs/bootcamp`.

## Project Overview

The system workflow is:

```text
Requirement Structuring
-> Risk Analysis
-> Test Plan
-> Overview Design
-> Black-Box Test Case Generation
-> Coverage Item Identification
-> Detailed Test Case Generation
-> Traceability Matrix / Result Analysis
-> Export
```

Optional branches include:

- White-Box State Modeling
- Test Oracle Generation

The frontend workbench includes the following pages:

- Workflow Overview
- Requirement Import
- Risk Analysis
- Test Plan
- Overview Design
- Black-Box Testing
- Coverage Identification
- Detailed Tests
- Traceability Matrix
- White-Box Modeling
- Test Oracle Generation
- Export Test Artifacts
- Server Status

## Generation Mode

AutoTestDesign uses remote Claude Code skills to generate structured requirements, risk analysis, test plans, overview designs, black-box cases, coverage items, detailed test cases, white-box models, test oracles, and integrated documents.

Remote mode is implemented in `AutoTestDesign_code/backend/autotestdesign/remote_claude.py`. The local machine uses `expect` with `ssh`/`scp` to deploy prompts, project files, and local `project_skills/` to the remote host, then runs:

```bash
claude -p --model <model>
```

Remote mode requires:

- Local `ssh`, `scp`, and `expect`.
- A reachable remote machine with a runnable `claude` CLI.
- Remote host, account, password, model, and skills path configured in `AutoTestDesign_code/backend/.env.local` or `.env`.

## Project Structure

```text
.
|-- AutoTestDesign_code/
|   |-- frontend/                 Vue 3 + Vite web workbench
|   |-- backend/
|   |   |-- workspace_api.py       Flask API entrypoint, port 5002
|   |   |-- autotestdesign/        Core test design package
|   |   |-- project_skills/        Remote Claude Code skills
|   |   |-- tests/                 Backend unit tests
|   |   `-- requirements.txt
|   |-- docs/                     Tool-side documentation
|   `-- output/                   Tool-side generated results, videos, evidence packages
`-- README.md
```

## Core Code Map

| Path | Current Responsibility |
| --- | --- |
| `AutoTestDesign_code/backend/workspace_api.py` | Flask API for requirement import, risk, black-box cases, coverage, detailed cases, white-box modeling, oracle generation, documents, and export |
| `AutoTestDesign_code/backend/autotestdesign/workflow_service.py` | Web workbench workflow, Test Plan, Overview Design, IEEE 829 Markdown, traceability, and evidence package |
| `AutoTestDesign_code/backend/autotestdesign/pipeline.py` | End-to-end artifact builder |
| `AutoTestDesign_code/backend/autotestdesign/remote_claude.py` | Remote Claude Code execution, skills deployment, project upload/clone, and JSON parsing |
| `AutoTestDesign_code/backend/autotestdesign/*_generation.py` | Remote skill calls and output normalization for each stage |
| `AutoTestDesign_code/backend/project_skills/` | Skill definitions for requirement, risk, black-box, coverage, detailed cases, oracle, suite, IEEE 829, and related outputs |
| `AutoTestDesign_code/frontend/src/App.vue` | Single-file Vue workbench containing all pages, state, downloads, and workflow operations |
| `AutoTestDesign_code/frontend/src/api/client.js` | Frontend JSON API client |

## Requirements

- Python 3.10+.
- `uv`, recommended for backend commands.
- Node.js `20.19+` or `22.12+`, required by `vite@8`.
- Docker, optional, for reproducing the Bootcamp Q&A Python 3.6 test environment.
- Remote mode additionally requires `ssh`, `scp`, `expect`, and a remote `claude` CLI.

Backend dependencies:

```text
AutoTestDesign_code/backend/requirements.txt
```

Frontend dependencies:

```text
AutoTestDesign_code/frontend/package.json
```

## Local Startup

Start the backend:

```bash
cd AutoTestDesign_code/backend
uv run --with flask --with pandas --with openpyxl python workspace_api.py
```

Backend URL:

```text
http://127.0.0.1:5002
```

Start the frontend:

```bash
cd AutoTestDesign_code/frontend
npm ci
npm run dev
```

Frontend URL:

```text
http://127.0.0.1:5173
```

`vite.config.js` proxies `/api` to `http://127.0.0.1:5002`.

If `uv` is not used, create a Python virtual environment in the backend directory and install dependencies:

```bash
python3 -m pip install -r requirements.txt
python3 workspace_api.py
```

## Remote Configuration

Copy the environment file:

```bash
cd AutoTestDesign_code/backend
cp .env.example .env.local
```

Then edit `.env.local`. Main variables:

```bash
AUTOTESTDESIGN_REMOTE_HOST=
AUTOTESTDESIGN_REMOTE_USER=
AUTOTESTDESIGN_REMOTE_PASSWORD=
AUTOTESTDESIGN_REMOTE_MODEL=
AUTOTESTDESIGN_REMOTE_WORKDIR=
AUTOTESTDESIGN_REMOTE_MAX_TURNS=
AUTOTESTDESIGN_REMOTE_TIMEOUT=
AUTOTESTDESIGN_REMOTE_SKILLS_DIR=
AUTOTESTDESIGN_REMOTE_PROJECTS_DIR=
AUTOTESTDESIGN_LOCAL_SKILLS_ROOT=project_skills
```

`.env.example` should be used only as a template. Replace it with your own credentials and do not commit real passwords or API keys.

## Backend API Summary

| Category | Endpoints |
| --- | --- |
| Status and remote projects | `GET /api/status`, `POST /api/projects/upload`, `GET /api/projects`, `POST /api/projects/clone`, `POST /api/workspace/probe` |
| Requirements | `POST /api/requirements/import`, `POST /api/requirements/local-structure`, `POST /api/requirements/structure` |
| Risk | `POST /api/requirements/risk`, `POST /api/risk/analyze` |
| Coverage and strategy | `POST /api/coverage/generate`, `POST /api/coverage/identify`, `POST /api/coverage/risk`, `POST /api/coverage/strategies`, `POST /api/technique/assign` |
| Black-box and detailed cases | `POST /api/black-box/generate`, `POST /api/black-box/local-generate`, `POST /api/detailed-tests/generate` |
| White-box and oracle | `POST /api/state-model/generate`, `POST /api/state-model/local-generate`, `POST /api/oracle/generate`, `POST /api/oracle/local-generate` |
| Analysis and improvement | `POST /api/coverage/analyze`, `POST /api/result/analyze`, `POST /api/improvement/suggest`, `POST /api/traceability/build`, `POST /api/suite/optimize` |
| Documents and export | `POST /api/test-plan/generate`, `POST /api/test-design/generate`, `POST /api/document/ieee829/generate`, `POST /api/export/evidence-package` |

Remote generation endpoints return errors when the remote service is not configured. Complete the remote configuration before executing model-generation actions.

## Testing and Verification

Backend full test suite:

```bash
cd AutoTestDesign_code/backend
uv run --with pytest --with pandas --with openpyxl --with flask pytest -q
```

Frontend build:

```bash
cd AutoTestDesign_code/frontend
npm ci
npm run build
```

Bootcamp Q&A external test suite:

```bash
bash test_scripts/qa/run_bootcamp_qa_docker.sh
```

This Docker script builds a Python 3.6-compatible environment and runs:

```text
test_scripts/qa/test_qa_enhanced.py
```

Historical execution log:

```text
autotestdesign_inputs_outputs/bootcamp_qa_docker_pytest_result.txt
```

## Target Application Testing Scope

The project testing scope covers 6 requirement groups in the Bootcamp Q&A module:

- Authentication access control.
- Question form validation.
- Answer creation validation.
- Vote integrity.
- Accepted answer authorization and state consistency.
- List, tag, search, and pagination behavior.

Target application copy:

```text
target_app/bootcamp/
```

Bootcamp Q&A enhanced pytest-django suite:

```text
test_scripts/qa/
```

## Export Contents

The frontend Export page can download generated tables as CSV/JSON. Main exportable tables include:

- `test_plan_document`
- `overview_design_document`
- `structured_requirements`
- `risk_register`
- `coverage_items`
- `coverage_strategies`
- `black_box_test_cases`
- `detailed_test_cases`
- `test_oracles`
- `state_states`
- `state_transitions`
- `state_test_sequences`
- `state_generated_test_cases`
- `coverage_gap_review`
- `optimized_test_suite`

## FAQ

**The frontend opens, but generation fails**

Check whether the backend is running at `127.0.0.1:5002`, and confirm that the remote Claude Code configuration is complete.

**Remote endpoints report missing configuration**

Check whether `AutoTestDesign_code/backend/.env.local` exists, and confirm that `AUTOTESTDESIGN_REMOTE_HOST`, `AUTOTESTDESIGN_REMOTE_USER`, `AUTOTESTDESIGN_REMOTE_PASSWORD`, and `AUTOTESTDESIGN_REMOTE_MODEL` are not empty.

**Remote endpoints hang or SSH fails**

Confirm that `expect` is installed locally, that the remote machine allows password SSH login, that the remote working directory exists or can be created, and that the remote shell can execute `claude -p --model ...`.

**Vite installation or build fails**

Check the Node.js version. `vite@8.0.14` requires Node.js `20.19+` or `22.12+`.
