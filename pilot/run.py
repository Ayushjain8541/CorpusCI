"""Run the synthetic pilot on trusted code from the default branch."""
import os
from pathlib import Path

from corpusci.github import Pull, main
from pilot.staging import staged_app


PILOT_DOCS = "pilot/knowledge"


def _start_staging(repo: Path, pull: Pull):
    return staged_app(
        repo, pull.base, pull.head, PILOT_DOCS, os.environ.get("CORPUSCI_PILOT_APP_MODE", "candidate"),
    )


if __name__ == "__main__":
    raise SystemExit(main(
        docs_dir=PILOT_DOCS, start_staging=_start_staging, status_context="corpusci/pilot",
        publish_status=os.environ.get("CORPUSCI_PILOT_PUBLISH_STATUS", "true") == "true",
    ))
