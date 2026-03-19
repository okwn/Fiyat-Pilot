FROM python:3.12-slim

WORKDIR /repo

COPY apps/api/requirements.txt ./apps/api/requirements.txt
RUN pip install --no-cache-dir -r ./apps/api/requirements.txt

COPY apps/api ./apps/api
COPY packages ./packages

# Ensure internal shared packages are importable by FastAPI/worker.
ENV PYTHONPATH=/repo/apps/api/src:/repo/apps/worker/src:/repo/packages/shared/src:/repo/packages/normalization/src:/repo/packages/relevance_engine/src:/repo/packages/pricing_engine/src:/repo/packages/source_connectors/src:/repo/packages/search_orchestrator/src

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

