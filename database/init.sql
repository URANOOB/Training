DO $$ BEGIN
  CREATE ROLE noc_reader LOGIN PASSWORD 'noc_reader_password';
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
GRANT CONNECT ON DATABASE noclab TO noc_reader;

