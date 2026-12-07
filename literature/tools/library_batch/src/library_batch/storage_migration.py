from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path


DEFAULT_INVENTORY_V1 = Path('/srv/literature/collections/gao_lab/full_corpus_inventory_v1.jsonl')
DEFAULT_INVENTORY_V2 = Path('/srv/literature/collections/gao_lab/full_corpus_inventory_v2.jsonl')
DEFAULT_PROVENANCE_V2 = Path('/srv/literature/collections/gao_lab/full_corpus_provenance_v2.json')
DEFAULT_LIBRARY_ROOT = Path('/srv/literature/library')


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def object_path(library_root: Path, digest: str) -> Path:
    if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError(f'invalid SHA-256: {digest!r}')
    return library_root / 'objects' / 'sha256' / digest[:2] / f'{digest}.pdf'


def verify_pdf(path: Path, expected_hash: str, expected_bytes: int, *, require_regular: bool = False) -> dict:
    if require_regular and path.is_symlink():
        raise RuntimeError(f'object is a symlink, not a regular file: {path}')
    if not path.is_file():
        raise RuntimeError(f'PDF is not a file: {path}')
    observed_bytes = path.stat().st_size
    if observed_bytes != expected_bytes:
        raise RuntimeError(f'PDF byte mismatch: {path}: expected {expected_bytes}, observed {observed_bytes}')
    with path.open('rb') as handle:
        magic_ok = handle.read(5) == b'%PDF-'
        handle.seek(max(0, expected_bytes - 2048))
        eof_ok = b'%%EOF' in handle.read()
    if not magic_ok:
        raise RuntimeError(f'invalid PDF magic: {path}')
    if not eof_ok:
        raise RuntimeError(f'missing PDF EOF: {path}')
    observed_hash = sha256(path)
    if observed_hash != expected_hash:
        raise RuntimeError(f'PDF hash mismatch: {path}: expected {expected_hash}, observed {observed_hash}')
    return {
        'path': str(path), 'sha256': observed_hash, 'bytes': observed_bytes,
        'pdf_magic_ok': magic_ok, 'pdf_eof_ok': eof_ok,
        'regular_file': not path.is_symlink(),
    }


def stage_pdf(source: Path, destination: Path, expected_hash: str, expected_bytes: int) -> dict:
    """Copy one verified PDF into its immutable object path without touching the source."""
    source_check = verify_pdf(source, expected_hash, expected_bytes)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not destination.is_symlink():
        try:
            destination_check = verify_pdf(destination, expected_hash, expected_bytes, require_regular=True)
        except RuntimeError as exc:
            raise RuntimeError(f'content-addressed object collision/mismatch at {destination}: {exc}') from exc
        return {'action': 'verified-existing-regular-file', 'source': source_check, 'destination': destination_check}

    action = 'replaced-symlink' if destination.is_symlink() else 'copied-new-regular-file'
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w+b', prefix=f'.{expected_hash}.', suffix='.tmp',
            dir=destination.parent, delete=False,
        ) as temp:
            temp_path = Path(temp.name)
            with source.open('rb') as source_handle:
                shutil.copyfileobj(source_handle, temp, length=1024 * 1024)
            temp.flush()
            os.fsync(temp.fileno())
        verify_pdf(temp_path, expected_hash, expected_bytes, require_regular=True)
        os.replace(temp_path, destination)
        temp_path = None
        dir_fd = os.open(destination.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
        destination_check = verify_pdf(destination, expected_hash, expected_bytes, require_regular=True)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return {'action': action, 'source': source_check, 'destination': destination_check}


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f'.{path.name}.tmp')
    with temp.open('w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n')
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def validate_objects(rows: list[dict], library_root: Path, *, additional_records: list[dict] | None = None) -> dict:
    present = [row for row in rows if row.get('actual_pdf_exists')]
    expected = [
        {'sha256': row['actual_pdf_sha256'], 'bytes': int(row['actual_pdf_bytes'])}
        for row in present
    ]
    expected.extend(additional_records or [])
    checks = []
    for row in expected:
        digest = row['sha256']
        checks.append(verify_pdf(
            object_path(library_root, digest), digest, int(row['bytes']),
            require_regular=True,
        ))
    object_files = list((library_root / 'objects' / 'sha256').glob('*/*.pdf'))
    expected_paths = {object_path(library_root, row['sha256']) for row in expected}
    observed_paths = set(object_files)
    return {
        'expected_count': len(expected), 'regular_object_count': len(checks),
        'unique_hashes': len({row['sha256'] for row in expected}),
        'total_bytes': sum(check['bytes'] for check in checks),
        'all_objects_valid': len(checks) == len(expected),
        'exact_object_set': observed_paths == expected_paths,
        'unexpected_objects': sorted(str(path) for path in observed_paths - expected_paths),
        'missing_objects': sorted(str(path) for path in expected_paths - observed_paths),
    }


def migrate_inventory(
    inventory_v1: Path = DEFAULT_INVENTORY_V1,
    library_root: Path = DEFAULT_LIBRARY_ROOT,
    inventory_v2: Path = DEFAULT_INVENTORY_V2,
    provenance_v2: Path = DEFAULT_PROVENANCE_V2,
    *, expected_count: int = 151, expected_total_bytes: int = 306451600,
) -> dict:
    rows = _read_jsonl(inventory_v1)
    present = [row for row in rows if row.get('actual_pdf_exists')]
    if len(present) != expected_count:
        raise RuntimeError(f'inventory PDF count mismatch: expected {expected_count}, observed {len(present)}')
    if len({row['actual_pdf_sha256'] for row in present}) != expected_count:
        raise RuntimeError('inventory PDF hashes are not unique')
    if sum(int(row['actual_pdf_bytes']) for row in present) != expected_total_bytes:
        raise RuntimeError('inventory PDF total bytes mismatch')

    migrated_at = datetime.now(UTC).isoformat()
    migration_records = []
    v2_rows = []
    for row in rows:
        updated = dict(row)
        historical = row.get('actual_pdf_path')
        updated['historical_archive_path'] = historical
        if row.get('actual_pdf_exists'):
            source = Path(historical)
            digest = row['actual_pdf_sha256']
            destination = object_path(library_root, digest)
            copy = stage_pdf(source, destination, digest, int(row['actual_pdf_bytes']))
            updated.update({
                'canonical_pdf_path': str(destination),
                'storage_state': 'canonical-regular-file-in-srv',
                'canonical_pdf_exists': True,
                'canonical_pdf_regular_file': True,
                'canonical_pdf_bytes': destination.stat().st_size,
                'canonical_pdf_sha256': sha256(destination),
                'canonical_pdf_magic_ok': True,
                'canonical_pdf_eof_ok': True,
                'canonical_verified_at': migrated_at,
            })
            migration_records.append({
                'legacy_index': row['legacy_index'],
                'historical_source_path': str(source),
                'canonical_object_path': str(destination),
                'sha256': digest, 'bytes': int(row['actual_pdf_bytes']),
                'copy_verification': copy,
                'source_removal_status': 'pending-parent-deletion',
            })
        else:
            updated.update({
                'canonical_pdf_path': None,
                'storage_state': 'no-local-pdf-in-v1-inventory',
                'canonical_pdf_exists': False,
                'canonical_pdf_regular_file': False,
                'canonical_verified_at': migrated_at,
            })
        v2_rows.append(updated)

    validation = validate_objects(rows, library_root)
    validation['all_objects_valid'] = bool(
        validation['all_objects_valid'] and validation['exact_object_set']
        and validation['regular_object_count'] == expected_count
        and validation['unique_hashes'] == expected_count
        and validation['total_bytes'] == expected_total_bytes
    )
    if not validation['all_objects_valid']:
        raise RuntimeError(f'canonical object validation failed: {validation}')

    manifest_path = library_root / 'manifests' / 'pdf_storage_migration_v1.json'
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        'manifest_version': 1, 'generated_at': migrated_at,
        'scope': 'gao-lab-full-corpus-storage-copy',
        'destructive_cleanup_performed': False,
        'source_removal_status': 'pending-parent-deletion',
        'inventory_v1': str(inventory_v1), 'inventory_v2': str(inventory_v2),
        'validation': validation, 'records': migration_records,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    _write_jsonl(inventory_v2, v2_rows)
    provenance = {
        'provenance_version': 2, 'created_at': migrated_at,
        'collection_id': 'gao-lab-full-corpus',
        'status': 'canonical-storage-copied-source-deletion-pending',
        'historical_inventory_v1': {'path': str(inventory_v1), 'sha256': sha256(inventory_v1), 'bytes': inventory_v1.stat().st_size},
        'inventory_v2': {'path': str(inventory_v2), 'sha256': sha256(inventory_v2), 'bytes': inventory_v2.stat().st_size},
        'storage_manifest': {'path': str(manifest_path), 'sha256': sha256(manifest_path), 'bytes': manifest_path.stat().st_size},
        'object_validation': validation,
        'notes': ['Archive source PDFs were not deleted or modified.', 'Source removal remains pending independent parent verification.'],
    }
    provenance_v2.parent.mkdir(parents=True, exist_ok=True)
    provenance_v2.write_text(json.dumps(provenance, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return {**validation, 'manifest': str(manifest_path), 'inventory_v2': str(inventory_v2), 'provenance_v2': str(provenance_v2)}


if __name__ == '__main__':
    print(json.dumps(migrate_inventory(), indent=2, sort_keys=True))
