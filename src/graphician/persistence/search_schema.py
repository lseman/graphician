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
CREATE TRIGGER IF NOT EXISTS search_projection_delete AFTER DELETE ON nodes BEGIN
    DELETE FROM meta WHERE key='search_projection_version'; END;
'''
