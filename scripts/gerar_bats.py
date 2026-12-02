"""
Gera (ou atualiza) automaticamente um arquivo .bat pronto para agendamento local
para cada rotina Python ativa em python/rotinas/.

Uso:
    python scripts/gerar_bats.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ROTINAS_DIR = ROOT_DIR / "python" / "rotinas"
BATS_ROTINAS_DIR = ROOT_DIR / "bats" / "rotinas"

BAT_TEMPLATE = """@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\\..\\executar_rotina.bat" "{rel_path}" %*
exit /b %ERRORLEVEL%
"""


def gerar() -> None:
    if BATS_ROTINAS_DIR.exists():
        shutil.rmtree(BATS_ROTINAS_DIR)
    BATS_ROTINAS_DIR.mkdir(parents=True, exist_ok=True)

    count = 0
    for py_file in sorted(ROTINAS_DIR.rglob("*.py")):
        if "_utils" in py_file.parts or "__pycache__" in py_file.parts or py_file.name == "__init__.py":
            continue

        rel_from_rotinas = py_file.relative_to(ROTINAS_DIR)
        rel_from_root = py_file.relative_to(ROOT_DIR).as_posix()

        bat_file = (BATS_ROTINAS_DIR / rel_from_rotinas).with_suffix(".bat")
        bat_file.parent.mkdir(parents=True, exist_ok=True)
        bat_file.write_text(BAT_TEMPLATE.format(rel_path=rel_from_root), encoding="utf-8", newline="\r\n")
        count += 1

    print(f"Gerados {count} arquivos .bat em {BATS_ROTINAS_DIR.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    gerar()
