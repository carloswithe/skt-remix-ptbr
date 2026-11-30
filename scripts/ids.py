"""IDs fixos do projeto.

O Foundry usa IDs de 16 caracteres alfanuméricos. Derivar do tipo e do nome interno
garante o mesmo ID para o mesmo documento em todos os atos.

Para documentos internos, componha o nome:
    doc_id("wall", "S1-02|0017")
    doc_id("page", "J1.4|areas")

Uso na linha de comando:
    python scripts/ids.py actor zephyros
"""
import hashlib
import string
import sys

ALFA = string.digits + string.ascii_uppercase + string.ascii_lowercase


def doc_id(tipo: str, slug: str) -> str:
    n = int.from_bytes(hashlib.sha256(f"skt|{tipo}|{slug}".encode()).digest(), "big")
    out = []
    for _ in range(16):
        n, r = divmod(n, 62)
        out.append(ALFA[r])
    return "".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("uso: python scripts/ids.py <tipo> <slug>")
    print(doc_id(sys.argv[1], sys.argv[2]))
