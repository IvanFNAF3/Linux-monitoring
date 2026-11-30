--liquibase formatted sql

--changeset lev:001-create-machines
CREATE TABLE machines (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    hostname VARCHAR(255),
    os_info VARCHAR(255),
    agent_key VARCHAR(255),
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE machines;
