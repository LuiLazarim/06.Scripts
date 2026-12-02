"""
Gera (ou atualiza) automaticamente um arquivo .bat pronto para agendamento local
para cada rotina Python ativa em python/rotinas/.

Faz sincronização incremental (compatível com pastas sincronizadas pelo OneDrive):
- Cria/atualiza apenas os .bat novos ou alterados;
- Remove apenas .bat órfãos (cujo .py não existe mais);
- Remove pastas vazias remanescentes sem falhar caso o OneDrive retenha lock momentâneo.

Uso:
    python scripts/gerar_bats.py
"""

from __future__ import annotations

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
    BATS_ROTINAS_DIR.mkdir(parents=True, exist_ok=True)

    esperados: set[Path] = set()
    criados = 0
    atualizados = 0
    removidos = 0

    for py_file in sorted(ROTINAS_DIR.rglob("*.py")):
        if "_utils" in py_file.parts or "__pycache__" in py_file.parts or py_file.name == "__init__.py":
            continue

        rel_from_rotinas = py_file.relative_to(ROTINAS_DIR)
        rel_from_root = py_file.relative_to(ROOT_DIR).as_posix()

        bat_file = (BATS_ROTINAS_DIR / rel_from_rotinas).with_suffix(".bat")
        esperados.add(bat_file.resolve())

        conteudo = BAT_TEMPLATE.format(rel_path=rel_from_root).replace("\r\n", "\n").replace("\n", "\r\n")
        bat_file.parent.mkdir(parents=True, exist_ok=True)

        if not bat_file.exists():
            bat_file.write_bytes(conteudo.encode("utf-8"))
            criados += 1
        else:
            atual = bat_file.read_bytes()
            if atual != conteudo.encode("utf-8"):
                bat_file.write_bytes(conteudo.encode("utf-8"))
                atualizados += 1

    # Remove apenas .bat órfãos (de rotinas removidas ou renomeadas)
    for existing_bat in sorted(BATS_ROTINAS_DIR.rglob("*.bat")):
        if existing_bat.resolve() not in esperados:
            try:
                existing_bat.unlink()
                removidos += 1
            except PermissionError:
                print(f"[AVISO] Não foi possível remover órfão (em uso pelo OneDrive): {existing_bat.relative_to(ROOT_DIR)}")

    # Limpa subpastas vazias (bottom-up), ignorando lock momentâneo do OneDrive
    for subdir in sorted((p for p in BATS_ROTINAS_DIR.rglob("*") if p.is_dir()), reverse=True):
        try:
            if not any(subdir.iterdir()):
                subdir.rmdir()
        except OSError:
            pass

    print(
        f"Sincronização concluída em {BATS_ROTINAS_DIR.relative_to(ROOT_DIR)} | "
        f"Ativos: {len(esperados)} | Criados: {criados} | Atualizados: {atualizados} | Removidos: {removidos}"
    )


if __name__ == "__main__":
    gerar()
