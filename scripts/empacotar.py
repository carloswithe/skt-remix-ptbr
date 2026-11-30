"""Gera os dois arquivos da release privada: entrega/module.zip e entrega/module.json.

O module.json fica na raiz do zip. Rode depois de validar e compilar.
O zip é para a sua conta: não publique nem compartilhe.

Uso:
    python scripts/empacotar.py
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "modulo" / "skt-remix-ptbr"
JA_COMPRIMIDOS = {".webp", ".png", ".jpg", ".jpeg", ".webm", ".mp4", ".ogg", ".mp3", ".opus"}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    modulo = json.loads((BASE / "module.json").read_text(encoding="utf-8"))
    faltando = [p["name"] for p in modulo["packs"] if not (BASE / p["path"] / "CURRENT").is_file()]
    if faltando:
        sys.exit(f"pacotes sem compilar: {', '.join(faltando)}")

    if not modulo.get("download", "").endswith(f"/v{modulo['version']}/module.zip"):
        sys.exit(f"o campo download do module.json não aponta para a versão {modulo['version']}")

    saida = RAIZ / "entrega" / "module.zip"
    saida.parent.mkdir(exist_ok=True)
    arquivos = sorted(p for p in BASE.rglob("*") if p.is_file() and p.name != ".gitkeep")
    with zipfile.ZipFile(saida, "w") as z:
        for caminho in arquivos:
            metodo = zipfile.ZIP_STORED if caminho.suffix.lower() in JA_COMPRIMIDOS else zipfile.ZIP_DEFLATED
            z.write(caminho, caminho.relative_to(BASE).as_posix(), compress_type=metodo)

    with zipfile.ZipFile(saida) as z:
        ruim = z.testzip()
        nomes = z.namelist()
    if ruim or "module.json" not in nomes or sum(n.endswith("module.json") for n in nomes) != 1:
        sys.exit("zip inválido")
    shutil.copyfile(BASE / "module.json", saida.parent / "module.json")
    print(f"versão {modulo['version']}, {saida.relative_to(RAIZ)}: {len(nomes)} arquivos, {saida.stat().st_size / 1_000_000:.1f} MB")


if __name__ == "__main__":
    main()
