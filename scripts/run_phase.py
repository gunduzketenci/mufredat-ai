#!/usr/bin/env python3
"""
Müfredat.ai — Phase Runner CLI
Kullanım:
  python scripts/run_phase.py analyze
  python scripts/run_phase.py generate
  python scripts/run_phase.py generate --kinds objective activity
  python scripts/run_phase.py version
"""
from __future__ import annotations
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mufredat.db import init_db, get_session
from mufredat.agents import AnalysisAgent, ContentAgent, VersionAgent


def main():
    parser = argparse.ArgumentParser(description="Müfredat.ai pipeline runner")
    parser.add_argument("phase", choices=["analyze", "generate", "version"])
    parser.add_argument("--kinds", nargs="*",
                        default=["objective", "activity", "assessment"],
                        help="İçerik türleri (generate fazı için)")
    args = parser.parse_args()

    init_db()
    db = get_session()
    try:
        if args.phase == "analyze":
            print("[*] Analiz başlıyor…")
            result = AnalysisAgent(db).run()
        elif args.phase == "generate":
            print(f"[*] İçerik üretimi başlıyor (türler: {args.kinds})…")
            result = ContentAgent(db).run(kinds=args.kinds)
        elif args.phase == "version":
            print("[*] Yeni versiyon üretimi başlıyor…")
            result = VersionAgent(db).run()

        print(f"[OK] {result}")
    except Exception as e:
        print(f"[HATA] {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
