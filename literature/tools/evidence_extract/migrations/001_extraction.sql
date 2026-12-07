PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS extraction_runs (
  run_id TEXT PRIMARY KEY,
  pilot_id TEXT NOT NULL UNIQUE,
  manifest_path TEXT NOT NULL,
  manifest_sha256 TEXT NOT NULL,
  config_sha256 TEXT NOT NULL,
  parser TEXT NOT NULL,
  parser_version TEXT NOT NULL,
  started_at TEXT NOT NULL,
  completed_at TEXT,
  status TEXT NOT NULL,
  content_sha256 TEXT
);
CREATE TABLE IF NOT EXISTS extraction_documents (
  run_id TEXT NOT NULL REFERENCES extraction_runs(run_id) ON DELETE CASCADE,
  pilot_id TEXT NOT NULL REFERENCES source_records(pilot_id),
  paper_id TEXT NOT NULL REFERENCES papers(paper_id),
  version_id TEXT NOT NULL REFERENCES paper_versions(version_id),
  file_sha256 TEXT,
  source_path TEXT,
  status TEXT NOT NULL,
  extraction_method TEXT,
  page_count INTEGER NOT NULL DEFAULT 0,
  content_sha256 TEXT,
  warnings_json TEXT NOT NULL,
  output_manifest_path TEXT,
  output_manifest_sha256 TEXT,
  PRIMARY KEY(run_id, pilot_id)
);
CREATE TABLE IF NOT EXISTS fulltext_pages (
  run_id TEXT NOT NULL,
  pilot_id TEXT NOT NULL,
  paper_id TEXT NOT NULL REFERENCES papers(paper_id),
  version_id TEXT NOT NULL REFERENCES paper_versions(version_id),
  file_sha256 TEXT NOT NULL,
  pdf_page INTEGER NOT NULL CHECK(pdf_page >= 1),
  printed_page_label TEXT,
  page_width REAL,
  page_height REAL,
  coordinate_convention TEXT,
  offset_convention TEXT NOT NULL,
  text TEXT NOT NULL,
  extraction_method TEXT NOT NULL,
  warnings_json TEXT NOT NULL,
  page_artifact_path TEXT NOT NULL,
  page_artifact_sha256 TEXT NOT NULL,
  PRIMARY KEY(run_id, pilot_id, pdf_page),
  FOREIGN KEY(run_id, pilot_id) REFERENCES extraction_documents(run_id, pilot_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS extraction_blocks (
  run_id TEXT NOT NULL,
  pilot_id TEXT NOT NULL,
  block_id TEXT NOT NULL,
  paper_id TEXT NOT NULL REFERENCES papers(paper_id),
  version_id TEXT NOT NULL REFERENCES paper_versions(version_id),
  file_sha256 TEXT NOT NULL,
  pdf_page INTEGER NOT NULL CHECK(pdf_page >= 1),
  text TEXT NOT NULL,
  char_start INTEGER NOT NULL CHECK(char_start >= 0),
  char_end INTEGER NOT NULL CHECK(char_end > char_start),
  bbox_json TEXT,
  parser_confidence REAL,
  warnings_json TEXT NOT NULL,
  PRIMARY KEY(run_id, pilot_id, block_id),
  FOREIGN KEY(run_id, pilot_id, pdf_page) REFERENCES fulltext_pages(run_id, pilot_id, pdf_page) ON DELETE CASCADE
);
