.PHONY: setup data transform dbt train score rank phase4-audit render-clip phase8-package verify-phase8 deployment-package verify-deployment demo qa preview phase2-visuals lint unit integration reproduce-fixture verify clean-copy docker-build ci test

setup:
	uv sync --extra dev

data:
	uv run passiq fetch --profile tournament

transform:
	uv run passiq normalize --profile tournament

dbt:
	uv run dbt build --project-dir dbt_passiq --profiles-dir dbt_passiq

train:
	uv run passiq train-models

score: train

rank:
	uv run passiq rank-decisions

phase4-audit:
	uv run passiq render-audit --limit 20 --output-dir reports/phase4

render-clip:
	uv run passiq render-clip --event-id $(EVENT_ID) --output-dir reports/media

phase8-package:
	uv run --locked passiq phase8-package

verify-phase8:
	uv run --locked passiq verify-phase8

deployment-package:
	uv run --locked passiq deployment-package

verify-deployment:
	uv run --locked passiq verify-deployment

demo:
	uv run streamlit run app/Home.py

qa:
	uv run passiq qa

preview:
	uv run passiq preview-pitch --output reports/phase1_preview.png

phase2-visuals:
	uv run passiq phase2-visuals --output-dir reports/phase2

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check .

unit:
	uv run --locked pytest -m "not integration"

reproduce-fixture:
	uv run --locked passiq reproduce-fixture --output-root .run/fixture

integration: reproduce-fixture
	PASSIQ_PROJECT_ROOT=.run/fixture uv run --locked pytest -m integration

verify:
	uv run --locked passiq verify-artifacts --root . --require-media

clean-copy:
	uv run --locked python scripts/validate_clean_copy.py

docker-build: reproduce-fixture
	docker build --build-arg PASSIQ_ARTIFACT_ROOT=.run/fixture -t passiq:local .

ci: lint unit reproduce-fixture integration clean-copy

