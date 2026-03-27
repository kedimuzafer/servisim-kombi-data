#!/usr/bin/env python3
"""
llm_parser.py — Kombi hata kodları LLM parser

Ham içerik (ham_icerik) alanından arıza kodlarını LLM ile temiz şekilde parse eder.

KURULUM:
  pip install aiohttp

KULLANIM:
  # Tek dosya test (dry-run)
  LLM_API_KEY=sk-... LLM_BASE_URL=https://... python llm_parser.py --test kombiler/baymak/luna-3-avant.json

  # Tek marka
  LLM_API_KEY=sk-... python llm_parser.py --brand baymak --concurrency 5

  # Tüm veri seti
  LLM_API_KEY=sk-... python llm_parser.py --all --concurrency 10

  # Dry-run (dosyaları değiştirmez, sadece gösterir)
  LLM_API_KEY=sk-... python llm_parser.py --all --dry-run

ENV:
  LLM_API_KEY   (zorunlu) API anahtarı
  LLM_BASE_URL  (opsiyonel) OpenAI-compatible base URL, default: https://api.openai.com/v1
  LLM_MODEL     (opsiyonel) Model adı, default: gpt-4o-mini
"""

import asyncio
import aiohttp
import json
import os
import sys
import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

# ─── Paths ───────────────────────────────────────────────────────────────────
SCRIPTS_DIR = Path(__file__).parent
BASE_DIR = SCRIPTS_DIR.parent
KOMBILER_DIR = BASE_DIR / "kombiler"
SEARCH_INDEX = BASE_DIR / "search-index.json"

# ─── Prompt ──────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """\
Sen bir kombi teknik veri çıkarma asistanısın.
Verilen ham metinden kombi arıza kodlarını ve açıklamalarını çıkarırsın.

KURALLAR:
1. Her arıza kodunu tam olarak çıkar (E01, F31, 10, A1, LED gibi her format geçerli).
2. Her kodun açıklaması SADECE o koda ait bilgiyi içermeli — bir sonraki kodun adını, marka adını veya model adını EKLEME.
3. Açıklamayı tam ve anlamlı yaz; kelimeyi yarıda kesme (ör: "Aşırı" değil "Aşırı Isınma Uyarısı").
4. Gereksiz noktalama ve tekrarları temizle.
5. Aynı kod metinde birden fazla kez geçiyorsa sadece bir kez ekle.
6. Sıralama metindeki sıraya göre olsun.
7. Açıklamaları Title Case yaz: her kelimenin ilk harfi büyük, geri kalan harfler küçük. Örnek: "Prosestat Hatası", "Aşırı Isınma Uyarısı", "Kullanım Suyu Sensör Arızası".

YANIT FORMATI — sadece JSON, başka hiçbir şey:
{"ariza_kodlari": [{"kod": "E01", "aciklama": "Açıklama metni"}]}
"""

# ─── LLM call ────────────────────────────────────────────────────────────────
async def call_llm(
    session: aiohttp.ClientSession,
    ham_icerik: str,
    api_key: str,
    base_url: str,
    model: str,
) -> list[dict]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Ham içerik:\n\n{ham_icerik}"},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }

    async with session.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json=payload,
        timeout=aiohttp.ClientTimeout(total=60),
    ) as resp:
        if resp.status != 200:
            body = await resp.text()
            raise RuntimeError(f"HTTP {resp.status}: {body[:200]}")
        data = await resp.json()

    content = data["choices"][0]["message"]["content"]
    parsed = json.loads(content)

    if "ariza_kodlari" not in parsed or not isinstance(parsed["ariza_kodlari"], list):
        raise ValueError(f"Beklenmedik LLM yanıtı: {content[:200]}")

    for item in parsed["ariza_kodlari"]:
        if "kod" not in item or "aciklama" not in item:
            raise ValueError(f"Eksik alan: {item}")

    return parsed["ariza_kodlari"]


# ─── Single file processor ────────────────────────────────────────────────────
async def process_file(
    session: aiohttp.ClientSession,
    json_path: Path,
    api_key: str,
    base_url: str,
    model: str,
    semaphore: asyncio.Semaphore,
    dry_run: bool,
) -> dict:
    async with semaphore:
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except Exception as e:
            return _result(json_path, "error", error=f"Dosya okunamadı: {e}")

        ham_icerik = data.get("ham_icerik", "").strip()
        if not ham_icerik:
            return _result(json_path, "skipped", reason="ham_icerik boş")

        rel = json_path.relative_to(BASE_DIR)

        try:
            ariza_kodlari = await call_llm(session, ham_icerik, api_key, base_url, model)
        except Exception as e:
            print(f"  ✗ {rel}: {e}", file=sys.stderr)
            return _result(json_path, "error", error=str(e))

        if dry_run:
            print(f"\n{'─'*60}")
            print(f"  FILE : {rel}")
            print(f"  KOD  : {len(ariza_kodlari)} adet")
            for k in ariza_kodlari[:5]:
                print(f"         {k['kod']:>6}  →  {k['aciklama']}")
            if len(ariza_kodlari) > 5:
                print(f"         ... +{len(ariza_kodlari) - 5} daha")
            return _result(json_path, "dry_run", count=len(ariza_kodlari))

        # Dosyayı güncelle
        data["ariza_kodlari"] = ariza_kodlari
        data["ariza_kodu_sayisi"] = len(ariza_kodlari)
        data["parse_meta"] = {
            "method": "llm",
            "model": model,
            "parsed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

        json_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"  ✓ {rel}  ({len(ariza_kodlari)} kod)")
        return _result(json_path, "ok", count=len(ariza_kodlari))


def _result(path: Path, status: str, **kwargs) -> dict:
    return {"file": str(path), "status": status, **kwargs}


# ─── File discovery ───────────────────────────────────────────────────────────
def find_model_files(brand: str | None = None) -> list[Path]:
    """index.json hariç tüm model dosyalarını döner."""
    root = KOMBILER_DIR / brand if brand else KOMBILER_DIR
    if not root.exists():
        sys.exit(f"HATA: Dizin bulunamadı: {root}")
    return sorted(p for p in root.rglob("*.json") if p.name != "index.json")


# ─── Search index rebuild ─────────────────────────────────────────────────────
def rebuild_search_index() -> int:
    entries = []
    for json_path in sorted(KOMBILER_DIR.rglob("*.json")):
        if json_path.name == "index.json":
            continue
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        marka_slug = json_path.parent.name
        for kod in data.get("ariza_kodlari", []):
            entries.append({
                "marka": data.get("marka", marka_slug.upper()),
                "model": data.get("model", ""),
                "marka_slug": marka_slug,
                "model_slug": data.get("slug", json_path.stem),
                "kod": kod["kod"],
                "aciklama": kod["aciklama"],
            })
    SEARCH_INDEX.write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(entries)


# ─── Main ─────────────────────────────────────────────────────────────────────
async def run(args: argparse.Namespace):
    api_key = os.environ.get("LLM_API_KEY", "")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", args.model)

    if not api_key:
        sys.exit("HATA: LLM_API_KEY environment variable eksik")

    # Dosya listesi
    if args.test:
        p = Path(args.test)
        if not p.is_absolute():
            p = BASE_DIR / args.test
        files = [p]
    elif args.brand:
        files = find_model_files(args.brand)
    else:
        files = find_model_files()

    total = len(files)
    print(f"Model        : {model}")
    print(f"Base URL     : {base_url}")
    print(f"Dosya sayısı : {total}")
    print(f"Concurrency  : {args.concurrency}")
    print(f"Dry-run      : {args.dry_run}")
    print()

    semaphore = asyncio.Semaphore(args.concurrency)
    t0 = time.monotonic()

    async with aiohttp.ClientSession() as session:
        results = await asyncio.gather(*[
            process_file(session, f, api_key, base_url, model, semaphore, args.dry_run)
            for f in files
        ])

    elapsed = time.monotonic() - t0

    ok       = [r for r in results if r["status"] == "ok"]
    dry      = [r for r in results if r["status"] == "dry_run"]
    errors   = [r for r in results if r["status"] == "error"]
    skipped  = [r for r in results if r["status"] == "skipped"]

    print(f"\n{'═'*60}")
    print(f"  Başarılı  : {len(ok)}")
    print(f"  Dry-run   : {len(dry)}")
    print(f"  Hata      : {len(errors)}")
    print(f"  Atlandı   : {len(skipped)}")
    print(f"  Süre      : {elapsed:.1f}s")

    if errors:
        print("\n  Hata detayları:")
        for r in errors:
            print(f"    {Path(r['file']).relative_to(BASE_DIR)}: {r.get('error')}")

    if not args.dry_run and ok:
        print()
        n = rebuild_search_index()
        print(f"  search-index.json → {n} kayıt")


def main():
    p = argparse.ArgumentParser(
        description="Kombi hata kodları LLM parser",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--test",  metavar="FILE",  help="Tek dosya test et")
    group.add_argument("--all",   action="store_true", help="Tüm dosyaları işle")
    group.add_argument("--brand", metavar="BRAND", help="Belirli markayı işle (ör: baymak)")

    p.add_argument("--concurrency", type=int, default=5,           help="Paralel istek sayısı (default: 5)")
    p.add_argument("--model",       default="gpt-4o-mini",         help="LLM model adı (default: gpt-4o-mini)")
    p.add_argument("--dry-run",     action="store_true",           help="Dosyaları değiştirme, sadece göster")

    asyncio.run(run(p.parse_args()))


if __name__ == "__main__":
    main()
