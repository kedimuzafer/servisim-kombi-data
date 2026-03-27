from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXCLUDES = {
    'manifest.json',
    'KOMBI_VERI.md',
}


def sha256_for_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def build_url(owner: str, repo: str, ref: str, relative_path: str) -> str:
    return f'https://cdn.jsdelivr.net/gh/{owner}/{repo}@{ref}/{relative_path}'


def main() -> None:
    parser = argparse.ArgumentParser(description='Generate CDN manifest for kombi dataset.')
    parser.add_argument('--owner', required=True)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--ref', default='main')
    args = parser.parse_args()

    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    brand_index = json.loads((ROOT / 'index.json').read_text(encoding='utf-8'))
    search_index = json.loads((ROOT / 'search-index.json').read_text(encoding='utf-8'))

    files: dict[str, dict[str, object]] = {}
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file():
            continue

        relative_path = path.relative_to(ROOT).as_posix()
        top_level_name = relative_path.split('/', 1)[0]
        if top_level_name == 'scripts' or relative_path in DEFAULT_EXCLUDES:
            continue

        files[relative_path] = {
            'url': build_url(args.owner, args.repo, args.ref, relative_path),
            'size': path.stat().st_size,
            'sha256': sha256_for_file(path),
        }

    manifest = {
        'schema_version': 1,
        'dataset': 'servisim-kombi-hata-kodlari',
        'version': version,
        'generated_at': datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        'distribution': {
            'provider': 'jsdelivr',
            'owner': args.owner,
            'repo': args.repo,
            'ref': args.ref,
        },
        'stats': {
            'brands': len(brand_index),
            'error_codes': len(search_index),
            'files': len(files),
            'top_level': {
                'brand_logos': len(list((ROOT / 'markalar').glob('*.png'))),
                'brand_index_entries': len(json.loads((ROOT / 'markalar' / 'index.json').read_text(encoding='utf-8'))),
            },
        },
        'entrypoints': {
            'version': files['VERSION'],
            'manifest': {
                'url': build_url(args.owner, args.repo, args.ref, 'manifest.json'),
            },
            'catalog': files['index.json'],
            'search_index': files['search-index.json'],
            'brand_logos': files['markalar/index.json'],
        },
        'files': files,
    }

    (ROOT / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )


if __name__ == '__main__':
    main()
