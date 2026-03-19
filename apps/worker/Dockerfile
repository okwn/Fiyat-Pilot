FROM python:3.12-slim

WORKDIR /repo

COPY apps/worker/requirements.txt ./apps/worker/requirements.txt
RUN pip install --no-cache-dir -r ./apps/worker/requirements.txt

COPY apps/worker ./apps/worker
COPY packages ./packages

ENV PYTHONPATH=/repo/apps/worker/src:/repo/packages/shared/src:/repo/packages/normalization/src:/repo/packages/relevance_engine/src:/repo/packages/pricing_engine/src:/repo/packages/source_connectors/src:/repo/packages/search_orchestrator/src

CMD ["python", "-m", "worker.main"]

