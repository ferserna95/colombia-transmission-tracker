FROM apache/airflow:3.4.1
COPY --chown=airflow:0 pyproject.toml README.md /opt/tracker/
COPY --chown=airflow:0 src /opt/tracker/src
RUN pip install --no-cache-dir /opt/tracker
