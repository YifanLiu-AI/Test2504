.PHONY: sync run build test legacy-test lint check release-bundle docker-build docker-run
.PHONY: sync-train doctor report download-data download-data-hf train-face finetune-emotion format

UV = uv run --locked
V3 = uv run --project legacy --python 3.11
TRAIN = $(V3) --extra train
RUFF = uvx ruff@0.17.8

sync:
	uv sync --locked

run:
	$(UV) python -m journal

build:
	$(UV) python -m journal.build

test:
	$(UV) python scripts/test.py

legacy-test:
	uv run --no-project --python 3.11 --with pytest==8.4.2 --with pyyaml==6.0.3 --with python-dotenv==1.2.1 python -m pytest -q tests

lint:
	$(RUFF) check main.py journal scripts src tests
	$(RUFF) format --check main.py journal scripts/import_cascades.py scripts/release_bundle.py scripts/test.py

format:
	$(RUFF) format main.py journal scripts/import_cascades.py scripts/release_bundle.py scripts/test.py

check: test lint legacy-test

release-bundle: test
	$(UV) python scripts/release_bundle.py

docker-build:
	docker compose build

docker-run:
	docker compose up --build

# Optional v3 runtime and training scripts
sync-train:
	uv sync --project legacy --python 3.11 --extra train --extra models --extra dev

doctor:
	$(V3) python main.py doctor

report:
	$(V3) python main.py report --mode offline

download-data:
	$(TRAIN) python scripts/download_datasets.py --preset fer2013 --local-dir data/raw

download-data-hf:
	$(TRAIN) hf download mrm8488/fer2013 --repo-type dataset --local-dir data/raw/fer2013

train-face:
	$(TRAIN) python scripts/train_yolo_face.py --model yolov26n.pt --data configs/datasets/face_detection.yaml --device 0

finetune-emotion:
	$(TRAIN) python scripts/finetune_emotion.py --data-root data/processed/emotion_cls --device cuda
