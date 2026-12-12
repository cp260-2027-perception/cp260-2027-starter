# The course environment as a container image, built from the same
# environment.yml as a laptop install. Uses: the shared JupyterHub, checking
# the repository in CI, and a fallback if a laptop install fails.
#
#     docker build -t cp260-2027 .
#     docker run --rm -p 8888:8888 -v "$PWD":/work cp260-2027
#
# (On Linux, add  --user "$(id -u):$(id -g)"  so saved files belong to you.)
#
# then open the http://127.0.0.1:8888/lab?token=... link it prints. Your
# repository is mounted at /work, so your edits stay on your laptop.
# Phone data: pulling from phyphox works as on a laptop. For Sensor Logger,
# add  -p 8000:8000  and give the phone your laptop's address, not the one
# the notebook prints from inside the container.
FROM mambaorg/micromamba:2.10.0-ubuntu24.04

USER root
# Libraries Open3D and OpenCV load at import time.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libegl1 libgomp1 libx11-6 libusb-1.0-0 \
 && rm -rf /var/lib/apt/lists/*
USER $MAMBA_USER

WORKDIR /opt/cp260-2027
COPY --chown=$MAMBA_USER:$MAMBA_USER environment.yml pyproject.toml README.md ./
COPY --chown=$MAMBA_USER:$MAMBA_USER src ./src
COPY --chown=$MAMBA_USER:$MAMBA_USER course-settings ./course-settings
RUN micromamba create -y -n cp260-2027 -f environment.yml \
 && micromamba clean -a -y

ENV ENV_NAME=cp260-2027
# The mounted repository's own package comes first, so edits in src/ are live.
ENV PYTHONPATH=/work/src
WORKDIR /work
EXPOSE 8888
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser"]
