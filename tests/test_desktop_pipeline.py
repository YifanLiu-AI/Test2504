"""Run the desktop recorder with synthetic frames, through storage and the journal import."""

import importlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import main
from emotisense.cli import run_cli
from emotisense.config import Config
from journal.convert import convert

LABELS = ["angry", "contempt", "disgust", "fear", "happy", "neutral", "sad", "surprise"]


@pytest.fixture
def simulated_video():
    """No device, network, GUI or external model packages are touched."""
    cv = MagicMock()
    frame = MagicMock(shape=(360, 640, 3))
    cv.VideoCapture.return_value.read.return_value = (True, frame)
    cv.CascadeClassifier.return_value.detectMultiScale.return_value = [(10, 20, 100, 100)]
    cv.waitKey.side_effect = [0] * (len(LABELS) - 1) + [ord("q")]
    recognizer = MagicMock()
    # The fourth prediction falls exactly on the log threshold. The database keeps it.
    recognizer.predict_emotions.side_effect = [
        (name, [(0.95 if i == 3 else 0.98) if i == col else 0.0 for col in range(8)])
        for i, name in enumerate(LABELS)
    ]
    stubs = {
        "cv2": cv,
        "numpy": SimpleNamespace(ndarray=object, argmax=lambda xs: xs.index(max(xs))),
        "hsemotion_onnx.facial_emotions": SimpleNamespace(
            HSEmotionRecognizer=lambda **kw: recognizer
        ),
        "deepface": None,
    }
    with patch.dict(sys.modules, stubs):
        yield cv


def test_live_recorder_to_offline_report_and_journal(simulated_video, tmp_path):
    config = tmp_path / "test.yaml"
    config.write_text(
        """
video: {frame_skip: 1}
emotion: {detector_type: hsemotion, detection_interval: 0, high_confidence_threshold: 95}
data: {log_file: text/events.log, database_path: db/all.db}
api: {enabled: false}
product: {reports_dir: reports}
""",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit) as done:
        main.main([f"--config={config}"])
    assert done.value.code == 0
    simulated_video.VideoCapture.return_value.release.assert_called_once()
    assert simulated_video.imshow.call_count == len(LABELS)
    db = Path("db/all.db")
    with closing(sqlite3.connect(db)) as connection:
        rows = connection.execute("SELECT emotion, probability FROM emotion_records ORDER BY id")
        assert rows.fetchall() == [(name, 95 if i == 3 else 98) for i, name in enumerate(LABELS)]
    log = Path("text/events.log").read_text(encoding="utf-8")
    assert len(log.splitlines()) == len(LABELS) - 1
    assert "fear" not in log
    assert "sad" in log and "happy" in log

    assert run_cli(["--config", str(config), "report", "--mode", "offline"]) == 0
    for mode in ("realtime", "offline"):
        file = next(Path("reports").glob(f"{mode}-report-*.json"))
        summary = json.loads(file.read_text(encoding="utf-8"))
        assert summary["db_stats"]["emotions"] == dict.fromkeys(LABELS, 1)
        assert summary["analysis_text"] is None
        assert "surprise" in file.with_suffix(".md").read_text(encoding="utf-8")

    before = db.read_bytes()
    browser_backup = convert(db, zone="UTC")
    assert [entry["label"] for entry in browser_backup["entries"]] == LABELS
    assert db.read_bytes() == before


@pytest.mark.parametrize("backend", ["hsemotion", "fer", "ensemble", "deepface"])
def test_every_backend_honors_the_same_log_threshold(simulated_video, tmp_path, backend):
    config = tmp_path / "config.yaml"
    config.write_text(
        f"emotion: {{detector_type: {backend}, high_confidence_threshold: 80}}",
        encoding="utf-8",
    )
    sys.modules["deepface"] = SimpleNamespace(DeepFace=MagicMock())
    detector = importlib.import_module("emotisense.detector").create_emotion_detector(
        Config(config)
    )
    assert not detector.is_high_confidence(80)
    assert detector.is_high_confidence(80.1)
    simulated_video.VideoCapture.assert_not_called()


def test_no_arguments_and_desktop_aliases_keep_camera_route(monkeypatch):
    app = MagicMock()
    monkeypatch.setitem(sys.modules, "emotisense.app", SimpleNamespace(EmotionDetectionApp=app))
    for args in ([], ["run"], ["legacy"], ["legacy", "run"]):
        with pytest.raises(SystemExit) as done:
            main.main(args)
        assert done.value.code == 0
    assert app.return_value.run.call_count == 4


def test_journal_compatibility_flags_use_no_devices(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "cv2", None)
    for args in (["--check"], ["journal", "--check"], ["--port=8811", "--check"]):
        main.main(args)
        assert " | OK | " in capsys.readouterr().out


def test_doctor_skips_camera_by_default_and_probes_only_on_request(simulated_video):
    assert run_cli(["doctor"]) == 0
    simulated_video.VideoCapture.assert_not_called()
    assert run_cli(["doctor", "--check-camera"]) == 0
    simulated_video.VideoCapture.return_value.release.assert_called_once()


def test_original_torch_and_onnx_use_the_same_named_detector(simulated_video):
    module = importlib.import_module("emotisense.advanced_detectors")
    torch_class = MagicMock()
    sys.modules["hsemotion.facial_emotions"] = SimpleNamespace(HSEmotionRecognizer=torch_class)
    assert module._hse_recognizer("torch") is torch_class
    assert module._hse_recognizer("onnx") is module._hse_recognizer("auto")
    with pytest.raises(ValueError):
        module._hse_recognizer("unsupported")
