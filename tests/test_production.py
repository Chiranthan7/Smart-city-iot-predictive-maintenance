"""Model artifacts: library versions are recorded and checked (no raw data needed)."""

import json
import logging
import shutil
import warnings
from pathlib import Path

import joblib
import pytest

from hsm import production

MODELS = Path(__file__).resolve().parent.parent / 'models'


def test_committed_models_record_their_scikit_learn_version():
    recorded = json.loads((MODELS / 'meta.json').read_text())['library_versions']
    assert recorded['scikit-learn'] == '1.9.1'


def test_installed_versions_match_the_committed_models():
    """Fails when requirements.txt and the models drift apart (the models would load with a warning)."""
    assert production.check_model_versions(MODELS) == []


@pytest.mark.parametrize('name', ['A_onset_long', 'A_prolonged_7d', 'B_developing'])
def test_models_load_without_version_warning(name):
    from sklearn.exceptions import InconsistentVersionWarning

    with warnings.catch_warnings():
        warnings.simplefilter('error', InconsistentVersionWarning)
        bundle = joblib.load(MODELS / f'{name}.joblib')
    assert hasattr(bundle['model'], 'predict_proba') and bundle['cols']


def test_version_mismatch_is_reported(tmp_path, caplog):
    shutil.copy(MODELS / 'meta.json', tmp_path / 'meta.json')
    meta = json.loads((tmp_path / 'meta.json').read_text())
    meta['library_versions'] = {'scikit-learn': '0.0.1'}
    (tmp_path / 'meta.json').write_text(json.dumps(meta))
    with caplog.at_level(logging.WARNING, logger='hsm.production'):
        mismatches = production.check_model_versions(tmp_path)
    assert mismatches == [('scikit-learn', '0.0.1', production.library_versions()['scikit-learn'])]
    assert 'trained with scikit-learn 0.0.1' in caplog.text


def test_models_without_recorded_versions_warn(tmp_path, caplog):
    (tmp_path / 'meta.json').write_text(json.dumps({'A_onset_long': {'n_train': 1}}))
    with caplog.at_level(logging.WARNING, logger='hsm.production'):
        assert production.check_model_versions(tmp_path) == []
    assert 'records no library versions' in caplog.text


def test_library_versions_cover_the_pickle_dependencies():
    assert set(production.library_versions()) == {'scikit-learn', 'numpy', 'pandas', 'joblib'}
