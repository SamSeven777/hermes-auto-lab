# Lily's literature library

The original tools cover [catalog management](tools/libraryctl), [batch ingestion](tools/library_batch), [page extraction](tools/evidence_extract), [lexical retrieval](tools/library_search), [semantic retrieval](tools/semantic_search), [assisted review](tools/library_assist) and [source acquisition](tools/utsw_fetch). The package includes source, migrations, schemas, test suites and available dependency manifests.

The SQLite snapshot and TSV in the library directory cover the original bibliographic records with DOI, PMID or PMCID identifiers. Author and identifier relationships are retained. Project annotations, unpublished observations, publisher PDFs and browser credentials are excluded. Historical pilot tests may depend on original source files and server paths.

From the repository root:

```sh
python3 -c "import sqlite3; db=sqlite3.connect('file:literature/library/catalog-publications.sqlite?mode=ro', uri=True); print(db.execute('select title,year from papers order by year desc limit 5').fetchall())"
```
