-- Runs automatically the first time the database container starts
-- (only when the pgdata volume is empty).

CREATE TABLE IF NOT EXISTS books (
    id               SERIAL PRIMARY KEY,
    title            VARCHAR(200) NOT NULL,
    author           VARCHAR(150) NOT NULL,
    isbn             VARCHAR(20)  NOT NULL UNIQUE,
    category         VARCHAR(60)  NOT NULL DEFAULT 'General',
    copies_total     INTEGER      NOT NULL CHECK (copies_total >= 1),
    copies_available INTEGER      NOT NULL CHECK (copies_available >= 0),
    created_at       TIMESTAMP    NOT NULL DEFAULT NOW(),
    CHECK (copies_available <= copies_total)
);

CREATE TABLE IF NOT EXISTS members (
    id         SERIAL PRIMARY KEY,
    full_name  VARCHAR(150) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    phone      VARCHAR(30)  NOT NULL DEFAULT '',
    joined_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS loans (
    id          SERIAL PRIMARY KEY,
    book_id     INTEGER NOT NULL REFERENCES books(id),
    member_id   INTEGER NOT NULL REFERENCES members(id),
    borrowed_on DATE    NOT NULL DEFAULT CURRENT_DATE,
    due_on      DATE    NOT NULL,
    returned_on DATE
);

CREATE INDEX IF NOT EXISTS idx_loans_active ON loans (member_id) WHERE returned_on IS NULL;
