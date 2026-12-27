FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/srv
WORKDIR /srv
RUN addgroup --system app && adduser --system --ingroup app app
COPY pyproject.toml ./
RUN if dpkg-query -W -f='${Status}' python3-setuptools 2>/dev/null | grep -q 'install ok installed'; then \
        apt-get update && apt-get purge --yes python3-setuptools && rm -rf /var/lib/apt/lists/*; \
    fi \
    && python -m pip uninstall --yes setuptools \
    && python -m pip install --no-cache-dir --upgrade "pip" "setuptools==78.1.1" "wheel>=0.46.2" "jaraco.context>=6.1.0" \
    && python -c "import setuptools; assert tuple(map(int, setuptools.__version__.split('.')[:2])) >= (78, 1), setuptools.__version__" \
    && python -m pip install --no-cache-dir .
COPY app ./app
COPY scripts ./scripts
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
