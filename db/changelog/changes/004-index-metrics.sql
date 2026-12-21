--liquibase formatted sql

--changeset lev:004-index-metrics-machine-created
CREATE INDEX idx_metrics_machine_created ON metrics (machine_id, created_at DESC);
--rollback DROP INDEX idx_metrics_machine_created;
