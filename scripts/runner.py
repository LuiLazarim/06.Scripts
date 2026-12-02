"""
Executor padronizado de rotinas Python do workspace 06.Scripts.

Uso:
    python scripts/runner.py --list
    python scripts/runner.py C0207
    python scripts/runner.py "python/rotinas/C02_Marketing/C0207 - Inscricoes - v2.py"
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ROTINAS_DIR = ROOT_DIR / "python" / "rotinas"
LOGS_DIR = ROOT_DIR / "logs"


def listar_rotinas() -> list[Path]:
    """Retorna todos os scripts .py ativos em python/rotinas (excluindo _utils e __init__)."""
    rotinas: list[Path] = []
    for path in sorted(ROTINAS_DIR.rglob("*.py")):
        if "_utils" in path.parts or "__pycache__" in path.parts or path.name == "__init__.py":
            continue
        rotinas.append(path)
    return rotinas


def extrair_codigo(path: Path) -> str:
    m = re.match(r"^([A-Za-z]\d+[A-Za-z]?)", path.name)
    return m.group(1).upper() if m else "-"


def resolver_alvo(alvo: str) -> Path:
    """Resolve um caminho direto ou um código/trecho de rotina (ex.: C0207, F0101C)."""
    candidato = Path(alvo)
    if not candidato.is_absolute():
        candidato = (ROOT_DIR / alvo).resolve()
    if candidato.is_file():
        return candidato

    rotinas = listar_rotinas()
    termo = alvo.strip().lower()

    # 1. Correspondência exata por código (prefixo antes de espaço ou hífen)
    exatas_codigo = [p for p in rotinas if extrair_codigo(p).lower() == termo]
    if len(exatas_codigo) == 1:
        return exatas_codigo[0]
    if len(exatas_codigo) > 1:
        print(f"Mais de uma rotina encontrada para o código '{alvo}':")
        for p in exatas_codigo:
            print(f"  - {p.relative_to(ROOT_DIR)}")
        print("Informe o caminho relativo completo da rotina desejada.")
        sys.exit(2)

    # 2. Correspondência parcial no nome do arquivo
    parciais = [p for p in rotinas if termo in p.name.lower()]
    if len(parciais) == 1:
        return parciais[0]
    if len(parciais) > 1:
        print(f"Mais de uma rotina corresponde a '{alvo}':")
        for p in parciais:
            print(f"  - {p.relative_to(ROOT_DIR)}")
        print("Informe um código mais específico ou o caminho relativo completo.")
        sys.exit(2)

    print(f"Erro: rotina '{alvo}' não encontrada em {ROTINAS_DIR}.")
    print("Use '--list' para ver todas as rotinas disponíveis.")
    sys.exit(1)


def executar(script_path: Path, dry_run: bool = False) -> int:
    rel_script = script_path.relative_to(ROOT_DIR)
    codigo = extrair_codigo(script_path)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", script_path.stem)[:60]
    log_file = LOGS_DIR / f"{safe_stem}_{timestamp}.log"

    print("=" * 72)
    print(f"Rotina   : {rel_script}")
    print(f"Código   : {codigo}")
    print(f"Python   : {sys.executable}")
    print(f"Início   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Log      : {log_file.relative_to(ROOT_DIR)}")
    print("=" * 72)

    if dry_run:
        print("[DRY-RUN] Validação concluída sem executar o script.")
        return 0

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    with log_file.open("w", encoding="utf-8", errors="replace") as lf:
        lf.write(f"Rotina: {rel_script}\n")
        lf.write(f"Python: {sys.executable}\n")
        lf.write(f"Inicio: {datetime.now().isoformat(timespec='seconds')}\n")
        lf.write("-" * 72 + "\n")
        lf.flush()

        proc = subprocess.Popen(
            [sys.executable, "-u", str(script_path)],
            cwd=str(script_path.parent),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lf.write(line)
            lf.flush()

        rc = proc.wait()
        lf.write("-" * 72 + "\n")
        lf.write(f"Termino: {datetime.now().isoformat(timespec='seconds')} | ExitCode: {rc}\n")

    print("=" * 72)
    print(f"Término  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | ExitCode: {rc}")
    print("=" * 72)
    return rc


def main() -> None:
    parser = argparse.ArgumentParser(description="Executor local de rotinas Python (06.Scripts)")
    parser.add_argument("alvo", nargs="?", help="Código da rotina (ex.: C0207) ou caminho relativo do script .py")
    parser.add_argument("--list", action="store_true", help="Lista todas as rotinas disponíveis")
    parser.add_argument("--dry-run", action="store_true", help="Resolve a rotina sem executá-la")
    args = parser.parse_args()

    if args.list:
        rotinas = listar_rotinas()
        print(f"Rotinas disponíveis ({len(rotinas)}):")
        for p in rotinas:
            print(f"  [{extrair_codigo(p):<8}] {p.relative_to(ROOT_DIR)}")
        return

    if not args.alvo:
        parser.print_help()
        sys.exit(1)

    script_path = resolver_alvo(args.alvo)
    sys.exit(executar(script_path, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
