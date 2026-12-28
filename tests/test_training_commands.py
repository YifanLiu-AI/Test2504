"""Check the data and training entry points without downloads or an accelerator."""

import runpy
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


@pytest.mark.parametrize("name", ["download_datasets", "train_yolo_face", "finetune_emotion"])
def test_help_works_before_installing_models(name):
    result = subprocess.run(
        [sys.executable, "-I", "-S", str(SCRIPTS / f"{name}.py"), "--help"],
        check=True,
        text=True,
        capture_output=True,
    )
    assert "usage:" in result.stdout


def run_script(monkeypatch, name, *args):
    script = SCRIPTS / f"{name}.py"
    monkeypatch.setattr(sys, "argv", [str(script), *args])
    runpy.run_path(str(script), run_name="__main__")


def test_download_keeps_the_selected_repo_folder(monkeypatch, tmp_path):
    download = MagicMock()
    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(snapshot_download=download))
    run_script(monkeypatch, "download_datasets", "--repo-id", "example/synthetic")
    download.assert_called_once_with(
        repo_id="example/synthetic",
        repo_type="dataset",
        local_dir=str(Path("data/raw/synthetic")),
        token=None,
    )
    assert (tmp_path / "data/raw/synthetic").is_dir()


def test_detection_training_forwards_checkpoint_and_settings(monkeypatch):
    factory = MagicMock()
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=factory))
    run_script(
        monkeypatch, "train_yolo_face", "--model", "local.pt", "--epochs", "2", "--device", "cpu"
    )
    factory.assert_called_once_with("local.pt")
    kwargs = factory.return_value.train.call_args.kwargs
    assert (kwargs["epochs"], kwargs["device"]) == (2, "cpu")
    assert Path(kwargs["data"]) == Path("configs/datasets/face_detection.yaml")


def test_finetuning_keeps_both_checkpoint_names(monkeypatch):
    """Dummy batches and a tiny in-memory model exercise both save calls."""
    torch = MagicMock()
    torch.cuda.is_available.return_value = False
    image, label = MagicMock(), MagicMock()
    label.to.return_value.size.return_value = 1
    loaders = SimpleNamespace(DataLoader=lambda *a, **kw: [(image, label)])
    dataset = SimpleNamespace(classes=["a", "b"], class_to_idx={"a": 0, "b": 1})
    vision = SimpleNamespace(
        datasets=SimpleNamespace(ImageFolder=lambda *a, **kw: dataset), transforms=MagicMock()
    )
    timm = MagicMock()
    scores = timm.create_model.return_value.return_value
    matches = MagicMock()
    matches.sum.return_value.item.return_value = 1
    scores.argmax.return_value.__eq__.return_value = matches
    for name, module in {
        "timm": timm,
        "torch": torch,
        "torch.optim": MagicMock(),
        "torch.optim.lr_scheduler": MagicMock(),
        "torch.utils.data": loaders,
        "torchvision": vision,
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    run_script(monkeypatch, "finetune_emotion", "--epochs", "1", "--num-classes", "2")
    timm.create_model.assert_called_once_with("resnet18", pretrained=True, num_classes=2)
    assert [call.args[1].name for call in torch.save.call_args_list] == ["best.pt", "last.pt"]
