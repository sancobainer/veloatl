FROM python:3.12-slim

# GDAL/GEOS for GeoDjango + SpatiaLite
RUN apt-get update && apt-get install -y \
    gdal-bin libgdal-dev \
    libsqlite3-mod-spatialite \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV SPATIALITE_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu/mod_spatialite.so
