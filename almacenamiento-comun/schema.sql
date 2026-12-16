-- Staging only. Use a separate test database. Bytes decimal; reservations count until reconciled.
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS ldh_asset_policy (
  id INTEGER PRIMARY KEY CHECK(id=1),
  max_bytes INTEGER NOT NULL CHECK(max_bytes BETWEEN 0 AND 9000000000),
  uploads_enabled INTEGER NOT NULL CHECK(uploads_enabled IN (0,1))
);
INSERT OR IGNORE INTO ldh_asset_policy VALUES (1,0,0);
CREATE TABLE IF NOT EXISTS ldh_asset_object (
  hash TEXT PRIMARY KEY CHECK(length(hash)=64 AND hash NOT GLOB '*[^0-9a-f]*'),
  kind TEXT NOT NULL CHECK(kind IN ('pdf','glb')),
  bytes INTEGER NOT NULL CHECK(bytes>0),
  state TEXT NOT NULL CHECK(state IN ('pending','ready')),
  created_ms INTEGER NOT NULL
);
CREATE TRIGGER IF NOT EXISTS ldh_asset_reserve_guard BEFORE INSERT ON ldh_asset_object
WHEN NOT EXISTS(SELECT 1 FROM ldh_asset_object WHERE hash=NEW.hash)
BEGIN
  SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM ldh_asset_policy WHERE id=1 AND uploads_enabled=1)
    THEN RAISE(ABORT,'LDH_UPLOAD_DISABLED') END;
  SELECT CASE WHEN COALESCE((SELECT SUM(bytes) FROM ldh_asset_object),0)+NEW.bytes >
    (SELECT max_bytes FROM ldh_asset_policy WHERE id=1)
    THEN RAISE(ABORT,'LDH_QUOTA') END;
END;
CREATE TABLE IF NOT EXISTS ldh_asset_reference (
  scope TEXT NOT NULL CHECK(scope IN ('ldh','eskala')),
  owner TEXT NOT NULL CHECK(length(owner) BETWEEN 1 AND 160),
  slot TEXT NOT NULL CHECK(length(slot) BETWEEN 1 AND 160),
  revision INTEGER NOT NULL CHECK(revision>=1),
  hash TEXT NOT NULL REFERENCES ldh_asset_object(hash),
  label TEXT NOT NULL CHECK(length(label) BETWEEN 1 AND 160),
  created_ms INTEGER NOT NULL,
  PRIMARY KEY(scope,owner,slot,revision)
);
CREATE INDEX IF NOT EXISTS ldh_asset_ref_hash ON ldh_asset_reference(hash);
CREATE TRIGGER IF NOT EXISTS ldh_asset_ref_ready BEFORE INSERT ON ldh_asset_reference
WHEN NOT EXISTS(SELECT 1 FROM ldh_asset_object WHERE hash=NEW.hash AND state='ready')
BEGIN SELECT RAISE(ABORT,'LDH_ASSET_NOT_READY'); END;
