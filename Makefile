.PHONY: sync sync-train run journal build test test-desktop test-journal legacy-test lint check
.PHONY: doctor doctor-camera report download-data download-data-hf train-face finetune-emotion format
.PHONY: release-bundle docker-build docker-run docker-journal

UV = uv run --locked --python 3.11
BASE = $(UV) --no-default-groups
TRAIN = $(BASE) --extra train
RUFF = $(BASE) --extra dev ruff

sync:
	uv sync --locked --python 3.11

sync-train:
	uv sync --locked --python 3.11 --extra train --extra models --extra dev

run:
	$(UV) python main.py

journal:
	$(BASE) python -m journal

build:
	$(BASE) python -m journal.build

doctor:
	$(BASE) python main.py doctor

doctor-camera:
	$(UV) python main.py doctor --check-camera

report:
	$(BASE) python main.py report --mode offline

download-data:
	$(TRAIN) python scripts/download_datasets.py --preset fer2013 --local-dir data/raw

download-data-hf:
	$(TRAIN) hf download mrm8488/fer2013 --repo-type dataset --local-dir data/raw/fer2013

train-face:
	$(TRAIN) python scripts/train_yolo_face.py --model yolov26n.pt --data configs/datasets/face_detection.yaml --device 0

finetune-emotion:
	$(TRAIN) python scripts/finetune_emotion.py --data-root data/processed/emotion_cls --device cuda

test-desktop:
	$(BASE) --extra dev python -m pytest -q tests

legacy-test: test-desktop

test-journal:
	$(BASE) python scripts/test.py

test: test-desktop test-journal

lint:
	$(RUFF) check main.py journal scripts src tests
	$(RUFF) format --check main.py journal scripts/import_cascades.py scripts/release_bundle.py scripts/test.py

format:
	$(RUFF) format main.py journal scripts src tests

check: test lint

release-bundle: test
	$(BASE) python scripts/release_bundle.py

docker-build:
	docker compose build emotisense

docker-run:
	docker compose run --rm emotisense

docker-journal:
	docker compose up --build --wait journal
