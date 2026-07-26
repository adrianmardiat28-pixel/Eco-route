---
name: waste-management-debugging
description: Use a root-cause-first workflow to debug, fix, and verify issues in the waste-management project.
applyTo:
  - "*.py"
  - "tests/**"
---

# Waste Management Debugging Skill

Use this skill when you need to investigate a bug, failing test, or regression in this repository.

## When to use
- Pytest failures such as `pytest -q tests/...`
- Streamlit runtime issues when running the app
- Problems in event storage, routing, dashboard logic, or model inference
- Changes that affect data flow or user-facing behavior

## Workflow
1. Reproduce the issue
   - Run the smallest relevant command first.
   - On Windows, prefer the project virtual environment, for example:
     - `.\venv\Scripts\python.exe -m pytest -q tests\test_event_store.py`
   - Capture the exact error message and stack trace.

2. Inspect the relevant files
   - Read the failing module and any nearby tests.
   - Check whether the problem is in app logic, data handling, or model-related code.
   - Review recent changes if the issue is newly introduced.

3. Identify the root cause before editing
   - Trace the data flow and confirm whether the bug comes from bad input, missing files, incorrect assumptions, or environment issues.
   - Avoid speculative fixes.

4. Add or update a regression test when possible
   - Prefer a focused test that captures the bug before changing implementation.
   - Keep the test minimal and specific.

5. Implement the smallest fix
   - Change only the logic responsible for the failure.
   - Avoid unrelated refactors.

6. Verify the result
   - Re-run the relevant pytest command.
   - If the change affects runtime behavior, run a smoke check such as the Streamlit app or a direct Python invocation.
   - Confirm that the original symptom is resolved and no new failures appear.

## Decision points
- If the issue is an environment or dependency problem, fix the environment first.
- If the issue is data-related, inspect the input shape, file content, or expected schema before changing logic.
- If the problem is not covered by tests, add one focused regression test before applying the fix.

## Definition of done
- The original issue is reproduced and resolved.
- Relevant tests pass.
- The fix is minimal, understandable, and verified with fresh evidence.

## Example prompts
- "Debug the failing event store tests and fix the root cause."
- "Investigate the Streamlit error when opening the dashboard."
- "Add a regression test for the route or event logic and make it pass."
