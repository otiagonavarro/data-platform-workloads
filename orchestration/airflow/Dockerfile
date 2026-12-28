ARG AIRFLOW_VERSION=3.4.1
FROM apache/airflow:${AIRFLOW_VERSION}-python3.12

# dependências das DAGs (no ambiente do Airflow)
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /tmp/requirements.txt

# dbt e OpenMetadata em virtualenvs isolados (evita conflito de dependências com o Airflow)
USER root
RUN mkdir -p /opt/venvs && chown airflow:0 /opt/venvs
USER airflow

ARG DBT_TRINO_VERSION=1.12.0
ARG OPENMETADATA_INGESTION_VERSION=2.1.2.0
RUN python -m venv /opt/venvs/dbt \
 && /opt/venvs/dbt/bin/pip install --no-cache-dir "dbt-trino==${DBT_TRINO_VERSION}" \
 && python -m venv /opt/venvs/openmetadata \
 && /opt/venvs/openmetadata/bin/pip install --no-cache-dir \
      "openmetadata-ingestion[trino,postgres,dbt,kafka,airflow,airbyte]==${OPENMETADATA_INGESTION_VERSION}" \
      asyncpg  # o Airflow embutido no extra [airflow] cria engine async a partir de SQL_ALCHEMY_CONN

# gerador sintético (services/synthetic-data-generator, contexto adicional "crm-synth" no compose)
COPY --from=crm-synth --chown=airflow:0 pyproject.toml README.md /tmp/crm-synth/
COPY --from=crm-synth --chown=airflow:0 src /tmp/crm-synth/src
RUN python -m venv /opt/venvs/crm-synth \
 && /opt/venvs/crm-synth/bin/pip install --no-cache-dir /tmp/crm-synth \
 && rm -rf /tmp/crm-synth

ENV PATH="${PATH}:/opt/venvs/dbt/bin"
ENV CRM_SYNTH_BIN=/opt/venvs/crm-synth/bin/crm-synth
