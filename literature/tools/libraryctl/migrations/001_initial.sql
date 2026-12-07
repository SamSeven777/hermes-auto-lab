PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS papers (
  paper_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  journal TEXT,
  year INTEGER CHECK(year IS NULL OR year BETWEEN 1600 AND 2200),
  publication_type TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identifiers (
  identifier_type TEXT NOT NULL,
  normalized_value TEXT NOT NULL,
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  is_canonical INTEGER NOT NULL DEFAULT 0 CHECK(is_canonical IN (0,1)),
  provenance TEXT NOT NULL,
  relation TEXT,
  PRIMARY KEY(identifier_type, normalized_value)
);
CREATE TABLE IF NOT EXISTS paper_versions (
  version_id TEXT PRIMARY KEY,
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  version_type TEXT NOT NULL,
  source_pilot_id TEXT NOT NULL UNIQUE,
  source_kind TEXT NOT NULL,
  source_index INTEGER,
  state TEXT NOT NULL,
  extraction_state TEXT NOT NULL,
  verified_at TEXT NOT NULL,
  verification_sources TEXT NOT NULL,
  reason TEXT,
  duplicate_hint TEXT
);
CREATE TABLE IF NOT EXISTS files (
  file_id TEXT PRIMARY KEY,
  version_id TEXT NOT NULL REFERENCES paper_versions(version_id) ON DELETE CASCADE,
  sha256 TEXT NOT NULL UNIQUE CHECK(length(sha256)=64),
  bytes INTEGER NOT NULL CHECK(bytes > 0),
  mime_type TEXT NOT NULL,
  path TEXT NOT NULL,
  pdf_magic_ok INTEGER NOT NULL CHECK(pdf_magic_ok IN (0,1)),
  verified_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS authors (
  author_id INTEGER PRIMARY KEY,
  display_name TEXT NOT NULL,
  family TEXT,
  given_name TEXT,
  orcid TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS paper_authors (
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  author_id INTEGER NOT NULL REFERENCES authors(author_id),
  position INTEGER NOT NULL,
  PRIMARY KEY(paper_id, author_id), UNIQUE(paper_id, position)
);
CREATE TABLE IF NOT EXISTS tags (
  tag TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS paper_tags (
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  tag TEXT NOT NULL REFERENCES tags(tag),
  provenance_type TEXT NOT NULL,
  provenance_detail TEXT NOT NULL,
  PRIMARY KEY(paper_id, tag, provenance_type, provenance_detail)
);
CREATE TABLE IF NOT EXISTS projects (
  project_id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS paper_projects (
  project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  role TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'included',
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY(project_id, paper_id, role)
);
CREATE TABLE IF NOT EXISTS accessions (
  paper_id TEXT NOT NULL REFERENCES papers(paper_id) ON DELETE CASCADE,
  database_name TEXT NOT NULL,
  accession TEXT NOT NULL,
  url TEXT,
  provenance TEXT NOT NULL,
  PRIMARY KEY(database_name, accession)
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
  run_id TEXT PRIMARY KEY,
  manifest_path TEXT NOT NULL,
  manifest_sha256 TEXT NOT NULL,
  started_at TEXT NOT NULL,
  completed_at TEXT,
  status TEXT NOT NULL,
  source_rows INTEGER NOT NULL DEFAULT 0,
  error TEXT
);
CREATE TABLE IF NOT EXISTS source_records (
  pilot_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES ingestion_runs(run_id),
  paper_id TEXT NOT NULL REFERENCES papers(paper_id),
  version_id TEXT NOT NULL REFERENCES paper_versions(version_id),
  raw_json TEXT NOT NULL,
  source_kind TEXT NOT NULL,
  source_path TEXT,
  source_sha256 TEXT,
  source_bytes INTEGER,
  ingested_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS validation_issues (
  issue_id INTEGER PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES ingestion_runs(run_id),
  pilot_id TEXT,
  paper_id TEXT REFERENCES papers(paper_id),
  severity TEXT NOT NULL,
  issue_type TEXT NOT NULL,
  message TEXT NOT NULL,
  source TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(run_id, pilot_id, issue_type, message)
);
