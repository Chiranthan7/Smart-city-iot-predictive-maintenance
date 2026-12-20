"""Shared data locations and skip markers for the test suite.

The repository ships the prepared web-app data (`appdata/`) but not the raw sensor exports or the full data
foundation built from them (the raw exports are not redistributed). Tests that need those inputs are skipped
with a clear reason when the data is missing, so `pytest` passes on a fresh clone and runs the full suite once
the data is available:

    FOUNDATION=<foundation dir> RAW=<raw export dir> HSM_REPLAY=<replay dir> pytest -q tests
"""

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _path(*names, default):
    for n in names:
        if os.environ.get(n):
            return Path(os.environ[n])
    return ROOT / default


FOUNDATION = _path('FOUNDATION', 'HSM_FOUNDATION', default='foundation')
RAW = _path('RAW', 'HSM_RAW', default='raw')
REPLAY = _path('HSM_REPLAY', default='replay')
APPDATA = _path('HSM_APPDATA', default='appdata')

requires_foundation = pytest.mark.skipif(
    not (FOUNDATION / 'manifest.json').exists(),
    reason=f'data foundation not found at {FOUNDATION} (build it with run_foundation.py, or set FOUNDATION=...)',
)
requires_raw = pytest.mark.skipif(
    not (RAW / 'devices_raw.csv').exists(),
    reason=f'raw sensor exports not found at {RAW} (set RAW=<dir with devices_raw.csv ...>)',
)
requires_replay = pytest.mark.skipif(
    not (REPLAY / 'sys_device_hour.parquet').exists(),
    reason=f'replay output not found at {REPLAY} (run `python -m hsm.cli replay`, or set HSM_REPLAY=...)',
)
requires_appdata = pytest.mark.skipif(
    not (APPDATA / 'snapshots.parquet').exists(),
    reason=f'prepared app data not found at {APPDATA} (set HSM_APPDATA=...)',
)
