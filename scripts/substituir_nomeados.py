#!/usr/bin/env python3
"""Troca os tokens oficiais dos personagens nomeados pelas imagens novas.

Sem --aplicar nada do módulo é alterado: o script só mostra o que faria
e grava a folha de prévia (antes e depois).
"""
import argparse
import re
import shutil
import unicodedata
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw

EXT = (".webp", ".png", ".jpg", ".jpeg")


def norm(texto):
    t = unicodedata.normalize("NFD", texto).lower()
    return re.sub(r"[^a-z0-9]", "", t)


def oficiais(pasta, item):
    """Arquivos do token oficial: lista fixa do yaml ou busca pelo nome."""
    if item.get("arquivos"):
        return [pasta / a for a in item["arquivos"] if (pasta / a).is_file()]
    alvo = norm(item["oficial"])
    achados = []
    for f in sorted(pasta.rglob("*")):
        if f.suffix.lower() not in EXT or re.match(r"n\d\d-", f.name):
            continue
        n = norm(f.stem)
        if n == alvo or (n.startswith(alvo) and n[len(alvo):].isdigit()):
            achados.append(f)
    return achados


def montar(origem, lado, mascara=True, aro=None):
    img = Image.open(origem).convert("RGBA")
    m = min(img.size)
    x, y = (img.width - m) // 2, (img.height - m) // 2
    img = img.crop((x, y, x + m, y + m)).resize((lado, lado), Image.LANCZOS)
    g = lado * 4  # desenha grande e reduz, para a borda sair lisa
    if aro:
        camada = Image.new("RGBA", (g, g), (0, 0, 0, 0))
        ImageDraw.Draw(camada).ellipse((0, 0, g - 1, g - 1), outline=aro, width=g // 28)
        img.alpha_composite(camada.resize((lado, lado), Image.LANCZOS))
    if mascara:
        disco = Image.new("L", (g, g), 0)
        ImageDraw.Draw(disco).ellipse((0, 0, g - 1, g - 1), fill=255)
        disco = disco.resize((lado, lado), Image.LANCZOS)
        img.putalpha(ImageChops.multiply(img.getchannel("A"), disco))
    return img


def salvar(img, destino):
    ext = destino.suffix.lower()
    if ext == ".webp":
        img.save(destino, "WEBP", quality=92, method=6)
    elif ext == ".png":
        img.save(destino, "PNG", optimize=True)
    else:  # JPG não tem transparência: usa fundo escuro
        fundo = Image.new("RGB", img.size, (24, 20, 16))
        fundo.paste(img, mask=img.getchannel("A"))
        fundo.save(destino, "JPEG", quality=92)


def folha(pares, destino, cel=200, colunas=4):
    if not pares:
        return
    larg, alt = 2 * cel + 24, cel + 24
    linhas = (len(pares) + colunas - 1) // colunas
    tela = Image.new("RGB", (colunas * larg, linhas * alt), (70, 70, 70))
    lapis = ImageDraw.Draw(tela)
    for i, (rotulo, antes, depois) in enumerate(pares):
        x, y = (i % colunas) * larg, (i // colunas) * alt
        for j, img in enumerate((antes, depois)):
            mini = img.resize((cel, cel), Image.LANCZOS)
            tela.paste(mini, (x + j * (cel + 4), y), mini)
        lapis.text((x + 4, y + cel + 6), rotulo, fill=(255, 255, 255))
    destino.parent.mkdir(parents=True, exist_ok=True)
    tela.save(destino)


def reverter(pasta, copias, aplicar):
    arquivos = [f for f in sorted(copias.rglob("*")) if f.is_file()]
    for f in arquivos:
        destino = pasta / f.relative_to(copias)
        print(("restaurado " if aplicar else "restauraria ") + str(destino))
        if aplicar:
            shutil.copy2(f, destino)
    print(f"{len(arquivos)} arquivo(s)" + ("" if aplicar else " (simulação)"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lista", default="dados/nomeados.yaml")
    ap.add_argument("--assets", default="modulo/skt-remix-ptbr/assets")
    ap.add_argument("--geradas", default="entrada/arte-gerada")
    ap.add_argument("--backup", default="backup/tokens-oficiais")
    ap.add_argument("--previa", default="previa/nomeados.png")
    ap.add_argument("--lado", type=int, default=512)
    ap.add_argument("--aro", help="cor de um aro fino, por exemplo #8A8062")
    ap.add_argument("--sem-mascara", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--reverter", action="store_true")
    a = ap.parse_args()

    pasta, copias = Path(a.assets) / "tokens", Path(a.backup)
    if not pasta.is_dir():
        raise SystemExit(f"Pasta não encontrada: {pasta}")
    if a.reverter:
        reverter(pasta, copias, a.aplicar)
        return

    itens = yaml.safe_load(Path(a.lista).read_text(encoding="utf-8"))["nomeados"]
    geradas = {f.stem.lower() for f in Path(a.geradas).rglob("*") if f.suffix.lower() in EXT}
    trocas, sem_imagem, sem_importar, sem_oficial, pares = 0, [], [], [], []
    for item in itens:
        base = f"{item['codigo'].lower()}-{item['slug']}-token"
        novo = pasta / f"{base}.webp"
        # exige a imagem que você gerou: nunca usa imagem provisória
        if base not in geradas:
            sem_imagem.append(item["codigo"])
            continue
        if not novo.is_file():
            sem_importar.append(item["codigo"])
            continue
        alvos = oficiais(pasta, item)
        if not alvos:
            sem_oficial.append(f"{item['codigo']} ({item['oficial']})")
            continue
        img = montar(novo, a.lado, not a.sem_mascara, a.aro)
        for alvo in alvos:
            rel = alvo.relative_to(pasta)
            copia = copias / rel
            antes = Image.open(copia if copia.is_file() else alvo).convert("RGBA")
            pares.append((f"{item['codigo']} {rel.as_posix()}", antes, img))
            if a.aplicar:
                if not copia.is_file():  # a cópia do oficial é feita uma única vez
                    copia.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(alvo, copia)
                salvar(img, alvo)
            print(("trocado   " if a.aplicar else "trocaria  ") + f"{rel.as_posix()} <- {novo.name}")
            trocas += 1

    folha(pares, Path(a.previa))
    print(f"\n{trocas} arquivo(s) " + ("trocado(s)" if a.aplicar else "a trocar (simulação)"))
    print(f"Sem imagem nova ({len(sem_imagem)}), seguem com o oficial: {', '.join(sem_imagem) or 'nenhum'}")
    print(f"Gerados mas não importados ({len(sem_importar)}): {', '.join(sem_importar) or 'nenhum'}")
    print(f"Token oficial não encontrado ({len(sem_oficial)}): {', '.join(sem_oficial) or 'nenhum'}")


if __name__ == "__main__":
    main()
