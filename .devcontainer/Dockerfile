# See here for image contents: https://github.com/devcontainers/images/tree/main/src/base-ubuntu

# [Choice] Ubuntu version: ubuntu-24.04, ubuntu-22.04
ARG VARIANT=ubuntu-24.04
FROM mcr.microsoft.com/vscode/devcontainers/base:${VARIANT}

# Redis server for RQ. In production this is the redis:7-alpine service in
# panel_app/docker-compose.yml; here it runs in the container itself so the app
# and worker can use their default REDIS_URL (redis://localhost:6379/0).
#
# GEOS/PROJ/HDF5/netCDF come as manylinux wheels for shapely, pyproj and
# netCDF4, so no system geo libraries are needed.
RUN apt-get update \
    && apt-get -y install --no-install-recommends redis-server \
    && rm -rf /var/lib/apt/lists/*
