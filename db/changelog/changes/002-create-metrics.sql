--liquibase formatted sql

--changeset lev:002-create-metrics
CREATE TABLE metrics (
    id BIGSERIAL PRIMARY KEY,
    machine_id BIGINT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    cpu_percent DOUBLE PRECISION NOT NULL CHECK (cpu_percent BETWEEN 0 AND 100),
    ram_percent DOUBLE PRECISION NOT NULL CHECK (ram_percent BETWEEN 0 AND 100),
    disk_percent DOUBLE PRECISION NOT NULL CHECK (disk_percent BETWEEN 0 AND 100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE metrics;
