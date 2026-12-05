# VASOTONIN Analysis Dockerfile
# Reproducible environment for VASOTONIN synthetic hypertension study analysis
# Supports: full analysis pipeline, verification, R validation, simulation

FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    r-base \
    r-base-dev \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    libfontconfig1-dev \
    libharfbuzz-dev \
    libfribidi-dev \
    libtiff5-dev \
    libjpeg-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install R packages needed for validation
RUN R -e "install.packages(c('mmrm', 'nlme', 'lme4', 'emmeans'), repos='https://cloud.r-project.org/', Ncpus=2)"

# Copy the entire repository
COPY . .

# Set PYTHONPATH
ENV PYTHONPATH=/app/src

# Create results directory
RUN mkdir -p /app/results/local_only /app/results/simulation

# Default command runs verification
CMD ["python", "scripts/verify_outputs.py"]

# Alternative commands (use docker run --entrypoint):
# Full analysis: docker run --entrypoint python vasotonin scripts/run_all.py
# Simulation:    docker run --entrypoint python vasotonin scripts/simulation_validation_full.py
# R validation:  docker run --entrypoint Rscript vasotonin -e "source('scripts/r_validation_mmrM.R')"
# Documentation: docker run --entrypoint python vasotonin scripts/documentation_consistency_check.py