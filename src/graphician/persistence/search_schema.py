"""SQL schema for derived retrieval data; safe to import without search code."""

_SCHEMA = '''
CREATE TABLE IF NOT EXISTS search_projection (
    node_id INTEGER PRIMARY KEY, ordinal INTEGER UNIQUE NOT NULL,
    label TEXT NOT NULL, bare TEXT NOT NULL, tokens TEXT NOT NULL,
    source TEXT NOT NULL, qname TEXT NOT NULL, nid TEXT NOT NULL,
    preferred INTEGER NOT NULL, name_length INTEGER NOT NULL
);
CREATE TRIGGER IF NOT EXISTS search_projection_insert AFTER INSERT ON nodes BEGIN
    DELETE FROM meta WHERE key='search_projection_version'; END;
DROP TRIGGER IF EXISTS search_projection_update;
CREATE TRIGGER IF NOT EXISTS search_projection_update_v2 AFTER UPDATE ON nodes
WHEN OLD.id IS NOT NEW.id OR OLD.kind IS NOT NEW.kind OR OLD.name IS NOT NEW.name
  OR OLD.qualified_name IS NOT NEW.qualified_name OR OLD.source_uri IS NOT NEW.source_uri
BEGIN DELETE FROM meta WHERE key='search_projection_version'; END;
CREATE TABLE IF NOT EXISTS search_content_changes (
    seq INTEGER PRIMARY KEY, generation TEXT NOT NULL, node_id INTEGER NOT NULL
);
DROP TRIGGER IF EXISTS search_content_update;
CREATE TRIGGER IF NOT EXISTS search_content_update_v2 AFTER UPDATE OF source_text, properties ON nodes
WHEN OLD.source_text IS NOT NEW.source_text OR OLD.properties IS NOT NEW.properties
BEGIN
    INSERT INTO search_content_changes(generation, node_id) VALUES (hex(randomblob(16)), NEW.id);
    DELETE FROM search_content_changes WHERE seq = last_insert_rowid() - 256;
END;
CREATE TRIGGER IF NOT EXISTS search_projection_delete AFTER DELETE ON nodes BEGIN
    DELETE FROM meta WHERE key='search_projection_version'; END;
'''

# A generation participates in the same transaction as its vectors, including
# external SQL updates. Rolled-back changes leave the old generation intact.
for _event in ("INSERT", "UPDATE", "DELETE"):
    _SCHEMA += f"""
DROP TRIGGER IF EXISTS embedding_generation_{_event.lower()};
CREATE TRIGGER IF NOT EXISTS embedding_epoch_{_event.lower()} AFTER {_event} ON embeddings
BEGIN
    INSERT INTO meta VALUES ('embedding_generation', hex(randomblob(16)))
    ON CONFLICT(key) DO UPDATE SET value=excluded.value;
END;
"""
