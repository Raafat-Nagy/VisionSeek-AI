.DEFAULT_GOAL := help

.PHONY: install backend-install frontend-install backend api frontend frontend-build download-dataset download-cifar10-dataset download-bing-dataset index search test docker clean help

TOP_K ?= 5
THRESHOLD ?=

help:
	@echo "Semantic Image Search — Make commands"
	@echo "  make install          Sync backend dependencies with uv and install frontend dependencies"
	@echo "  make backend          Start FastAPI at http://localhost:8000"
	@echo "  make api              Alias for make backend"
	@echo "  make frontend         Start Vite at http://localhost:5173"
	@echo "  make download-dataset Download 5 curated images for a fast smoke test"
	@echo "  make download-cifar10-dataset Download labelled CIFAR-10 images (slower)"
	@echo "  make download-bing-dataset Download web images from Bing (noisy labels)"
	@echo "  make index            Build FAISS index from backend/data/images"
	@echo "  make search QUERY=dog Search the indexed dataset by text"
	@echo "  make test             Run backend tests"
	@echo "  make frontend-build   Build the production frontend"
	@echo "  make docker           Start the Docker Compose stack"
	@echo "  make clean            Remove generated FAISS index and Python cache"

install: backend-install frontend-install

backend-install:
	@test -f backend/.env || cp backend/.env.example backend/.env
	cd backend && uv sync --group dev

frontend-install:
	cd frontend && npm ci

download-dataset:
	cd backend && uv run python -m scripts.download_quick_dataset

download-cifar10-dataset:
	cd backend && uv run python -m scripts.download_cifar10

download-bing-dataset:
	cd backend && uv run python -m scripts.download_dataset

index:
	cd backend && uv run python -m scripts.cli index

search:
	cd backend && uv run python -m scripts.cli search --text "$(QUERY)" --top_k "$(TOP_K)" $(if $(THRESHOLD),--threshold "$(THRESHOLD)",)

backend:
	clear
	cd backend && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

api: backend

frontend:
	clear
	cd frontend && npm run dev -- --host 0.0.0.0

frontend-build:
	cd frontend && npm run build

test:
	cd backend && uv run pytest

docker:
	@test -f backend/.env || cp backend/.env.example backend/.env
	docker compose up --build

clean:
	rm -rf backend/data/faiss/* backend/.venv
	find backend -type d -name "__pycache__" -prune -exec rm -rf {} +
