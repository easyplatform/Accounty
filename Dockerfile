FROM condaforge/miniforge3:latest

WORKDIR /app

RUN apt-get update && \
    apt-get install --no-install-recommends --yes \
        fonts-dejavu-core \
        libfontconfig1 \
        libglib2.0-0 \
        libcairo2 \
        libgdk-pixbuf-2.0-0 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libpangoft2-1.0-0 \
        shared-mime-info && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.yml /app/requirements.yml

ARG API_PORT

RUN mamba env create -f /app/requirements.yml && \
    mamba clean --all --yes

ENV CONDA_DEFAULT_ENV=spark
ENV PATH=/opt/conda/envs/spark/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV API_PORT=${API_PORT}

COPY . /app

EXPOSE ${API_PORT}

ENTRYPOINT ["python", "main.py"]
