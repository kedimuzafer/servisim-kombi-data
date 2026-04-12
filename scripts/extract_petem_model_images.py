#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DATASET_ROOT = SCRIPT_DIR.parent
REPO_ROOT = DATASET_ROOT.parent

DEFAULT_SOURCE_DIR = Path('/home/mert/base.1-decompiled/resources/assets/Files')

TAG_RE = re.compile(r'\{<TR>(.*?)<TR>\}')

TR_MAP = str.maketrans({
    'ç': 'c',
    'ğ': 'g',
    'ı': 'i',
    'ö': 'o',
    'ş': 's',
    'ü': 'u',
    'Ç': 'c',
    'Ğ': 'g',
    'İ': 'i',
    'I': 'i',
    'Ö': 'o',
    'Ş': 's',
    'Ü': 'u',
})


def clean_tagged_title(value: str) -> str:
    if not value:
        return ''
    match = TAG_RE.search(value)
    return (match.group(1) if match else value).strip()


def norm(value: str) -> str:
    value = clean_tagged_title(value).translate(TR_MAP).lower()
    return re.sub(r'[^a-z0-9]+', '', value)


def load_dataset_models() -> dict[str, dict[str, str]]:
    """Returns {brand_slug: {model_slug: model_name}}."""
    result: dict[str, dict[str, str]] = {}
    kombiler_dir = DATASET_ROOT / 'kombiler'

    for brand_index in sorted(kombiler_dir.glob('*/index.json')):
        data = json.loads(brand_index.read_text(encoding='utf-8'))
        brand_slug = data['slug']
        models = {
            entry['slug']: entry['model']
            for entry in data.get('modeller', [])
        }
        result[brand_slug] = models

    return result


def build_brand_alias_map(dataset_models: dict[str, dict[str, str]]) -> dict[str, str]:
    aliases: dict[str, str] = {}

    for brand_slug in dataset_models:
        aliases[norm(brand_slug)] = brand_slug

    manual = {
        'eca': 'e-c-a',
        'eca': 'e-c-a',
        'eca.': 'e-c-a',
        'vailant': 'vaillant',
        'daikin': 'daikin-daylux',
        'demirdokum': 'demirdokum',
        'fondital': 'fondital',
        'termoteknik': 'termoteknik',
        'termodinamik': 'termodinamik',
        'arcelik': 'arcelik',
    }
    for key, value in manual.items():
        aliases[norm(key)] = value

    return aliases


def choose_model_slug(model_title: str, model_index: dict[str, list[str]]) -> str | None:
    key = norm(model_title)
    if not key:
        return None

    exact = model_index.get(key)
    if exact and len(exact) == 1:
        return exact[0]

    if exact and len(exact) > 1:
        return sorted(exact, key=len)[0]

    fuzzy = [
        slug_list[0]
        for candidate_key, slug_list in model_index.items()
        if key in candidate_key or candidate_key in key
    ]

    fuzzy = sorted(set(fuzzy))
    if len(fuzzy) == 1:
        return fuzzy[0]

    return None


def main() -> None:
    parser = argparse.ArgumentParser(description='Extract model images from petem.kombi.ariza decompiled assets.')
    parser.add_argument('--source-dir', type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument('--copy-images', action='store_true')
    args = parser.parse_args()

    dataset_models = load_dataset_models()
    brand_aliases = build_brand_alias_map(dataset_models)

    public_model_dir = REPO_ROOT / 'public' / 'kombi' / 'modeller'
    dataset_model_dir = DATASET_ROOT / 'model-gorseller'
    report_path = dataset_model_dir / 'README.md'
    public_index_path = public_model_dir / 'index.json'
    dataset_index_path = dataset_model_dir / 'index.json'

    public_model_dir.mkdir(parents=True, exist_ok=True)
    dataset_model_dir.mkdir(parents=True, exist_ok=True)

    if args.copy_images and public_model_dir.exists():
        for child in public_model_dir.glob('*'):
            if child.is_file():
                child.unlink()
            elif child.is_dir():
                shutil.rmtree(child)

    mappings: dict[str, dict[str, str]] = {}
    brand_stats: dict[str, dict[str, int]] = defaultdict(lambda: {'mapped': 0, 'unmatched': 0})
    unmatched: list[dict[str, str]] = []

    source_files = sorted(args.source_dir.glob('*.json'))

    for json_file in source_files:
        try:
            data = json.loads(json_file.read_text(encoding='utf-8-sig'))
        except Exception:
            continue

        table_items = data.get('tableItems')
        if not isinstance(table_items, list):
            continue

        brand_title = clean_tagged_title(data.get('title', ''))
        brand_norm = norm(brand_title)
        brand_slug = brand_aliases.get(brand_norm)

        if not brand_slug or brand_slug not in dataset_models:
            continue

        model_index: dict[str, list[str]] = defaultdict(list)
        for model_slug, model_name in dataset_models[brand_slug].items():
            model_index[norm(model_slug)].append(model_slug)
            model_index[norm(model_name)].append(model_slug)

        for item in table_items:
            model_title = clean_tagged_title(item.get('title', ''))
            image_name = item.get('imageName', {}).get('name')
            if not model_title or not image_name:
                continue

            src_image = args.source_dir / f'{image_name}.png'
            if not src_image.exists():
                unmatched.append({
                    'brand_slug': brand_slug,
                    'brand': brand_title,
                    'model': model_title,
                    'reason': f'source image missing: {image_name}.png',
                })
                brand_stats[brand_slug]['unmatched'] += 1
                continue

            model_slug = choose_model_slug(model_title, model_index)
            if not model_slug:
                unmatched.append({
                    'brand_slug': brand_slug,
                    'brand': brand_title,
                    'model': model_title,
                    'reason': 'model slug not matched',
                })
                brand_stats[brand_slug]['unmatched'] += 1
                continue

            relative_path = f'{brand_slug}/{model_slug}.png'
            key = f'{brand_slug}/{model_slug}'

            if args.copy_images:
                target_path = public_model_dir / relative_path
                target_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_image, target_path)

            mappings[key] = {
                'path': relative_path,
                'brand_slug': brand_slug,
                'brand': brand_title,
                'model_slug': model_slug,
                'model': model_title,
                'source_file': json_file.name,
                'source_image': src_image.name,
            }
            brand_stats[brand_slug]['mapped'] += 1

    public_index = {
        key: f"/kombi/modeller/{meta['path']}"
        for key, meta in sorted(mappings.items())
    }

    dataset_index = {
        'generated_from': str(args.source_dir),
        'total_mapped': len(mappings),
        'total_unmatched': len(unmatched),
        'models': dict(sorted(mappings.items())),
        'unmatched': unmatched,
    }

    public_index_path.write_text(json.dumps(public_index, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    dataset_index_path.write_text(json.dumps(dataset_index, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    summary_lines = [
        '# Petem Model Gorsel Eslesmesi',
        '',
        '- Kaynak APK package: `petem.kombi.ariza`',
        f'- Kaynak klasor: `{args.source_dir}`',
        f'- Eslesen model gorseli: **{len(mappings)}**',
        f'- Eslesemeyen kayit: **{len(unmatched)}**',
        '',
        '## Marka Bazli Ozet',
        '',
        '| Marka Slug | Eslesen | Eslesemeyen |',
        '|---|---:|---:|',
    ]

    for brand_slug in sorted(brand_stats.keys()):
        stat = brand_stats[brand_slug]
        summary_lines.append(f"| {brand_slug} | {stat['mapped']} | {stat['unmatched']} |")

    if unmatched:
        summary_lines.extend([
            '',
            '## Eslesemeyen Kayitlar (ilk 80)',
            '',
            '| Marka | Model | Sebep |',
            '|---|---|---|',
        ])
        for row in unmatched[:80]:
            summary_lines.append(f"| {row['brand_slug']} | {row['model']} | {row['reason']} |")

    report_path.write_text('\n'.join(summary_lines) + '\n', encoding='utf-8')

    print(f'mapped={len(mappings)} unmatched={len(unmatched)}')
    print(f'public index: {public_index_path}')
    print(f'dataset index: {dataset_index_path}')
    print(f'report: {report_path}')


if __name__ == '__main__':
    main()
