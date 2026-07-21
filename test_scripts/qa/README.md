# Q&A Enhanced Test Scripts

These tests are designed as an external enhanced suite for Bootcamp's Q&A module. They are intended to be executed from the Bootcamp project root at the fixed baseline commit.

## Environment

Bootcamp targets Python 3.6/3.7 and Django 2.2.x. Use the project's Docker workflow or a compatible Python 3.6/3.7 virtual environment.

## Recommended Docker Run

From the project root:

```bash
bash test_scripts/qa/run_bootcamp_qa_docker.sh
```

This builds a Python 3.6 compatibility image and runs the Q&A pytest suite against the fixed Bootcamp baseline. The verified Docker result is:

```text
15 passed, 2 xfailed, 2 warnings in 1.73s
```

The raw execution log is stored at `autotestdesign_inputs_outputs/bootcamp_qa_docker_pytest_result.txt`.

## Manual Legacy Run

From `target_app/bootcamp`:

```bash
pip install -r requirements/local.txt
pytest ../../test_scripts/qa/test_qa_enhanced.py --ds=config.settings.test -q
```

If the local machine cannot install the legacy dependency set, use the Docker workflow above. The Docker path is the verified execution path for the final project evidence.

## Notes

Two tests are marked `xfail` intentionally. They encode security and validation expectations that the Bootcamp baseline does not fully enforce:

- Non-owner users should not be able to accept an answer for another user's question.
- Invalid vote values should be rejected instead of being treated as downvotes.

These expected failures are used as evidence in the improvement section of the detailed test design document.
