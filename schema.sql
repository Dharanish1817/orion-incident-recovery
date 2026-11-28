CREATE TABLE incidents(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, service text NOT NULL, logs jsonb NOT NULL, signals jsonb NOT NULL, diagnosis jsonb, action text, created_at timestamptz DEFAULT now());
CREATE TABLE runbooks(service text PRIMARY KEY, action text NOT NULL);
INSERT INTO runbooks VALUES ('demo-worker','simulate_restart');
