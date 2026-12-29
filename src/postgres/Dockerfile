# Official PostgreSQL plus the PostGIS extension.
# We install it ourselves so that it also runs natively on Apple Silicon.
FROM postgres:17
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-postgis-3 \
 && rm -rf /var/lib/apt/lists/*
COPY init.sql /docker-entrypoint-initdb.d/
