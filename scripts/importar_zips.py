"""Importa os zips de mapas e tokens para o módulo.

Mapas: a tabela 14.1 de entrada/docs/01-estrutura-modulo.md é a fonte dos nomes.
A versão dos jogadores vai para assets/maps/oficiais/ e a do Mestre para
assets/maps/oficiais/mestre/. Tokens vão para assets/tokens/ com hífens.

Os zips são só lidos: nada é extraído para o disco fora das imagens convertidas.
Arquivo de destino que já existe é mantido (use --forcar para gerar de novo, o que
desfaz cortes de grade feitos depois da importação).

Uso:
    python scripts/importar_zips.py [--forcar]
"""
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
DOC01 = RAIZ / "entrada" / "docs" / "01-estrutura-modulo.md"
ZIPS = RAIZ / "entrada" / "zips"
ASSETS = RAIZ / "modulo" / "skt-remix-ptbr" / "assets"
PREVIA = RAIZ / "previa"
PREFIXO = "modules/skt-remix-ptbr/assets/"
QUALIDADE_MAPA = 90
QUALIDADE_TOKEN = 90

Image.MAX_IMAGE_PIXELS = 120_000_000  # o maior mapa oficial tem cerca de 31 milhões


def slug(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")


def ler_tabela_mapas() -> list[dict]:
    texto = DOC01.read_text(encoding="utf-8")
    inicio = texto.index("### 14.1 Mapas oficiais")
    fim = texto.index("### 14.2", inicio)
    mapas = []
    for linha in texto[inicio:fim].splitlines():
        if not re.match(r"\| S\d-\d\d \|", linha):
            continue
        cel = [c.strip() for c in linha.strip().strip("|").split("|")]
        origens = re.findall(r"`([^`]+)`", cel[2])
        destino = re.search(r"`([^`]+)`", cel[6]).group(1)
        medida = re.match(r"(\d+)x(\d+)", cel[3])
        mapas.append({
            "codigo": cel[0],
            "nome": cel[1],
            "origem": origens[0],
            "origem_mestre": origens[1] if len(origens) > 1 else None,
            "destino": destino,
            "pixels_previstos": [int(medida.group(1)), int(medida.group(2))] if medida else None,
        })
    return mapas


def abrir_zip(parte_do_nome: str) -> zipfile.ZipFile:
    achados = [p for p in ZIPS.glob("*.zip") if parte_do_nome.lower() in p.name.lower()]
    if len(achados) != 1:
        sys.exit(f"esperava um zip com '{parte_do_nome}' em {ZIPS}, achei {len(achados)}")
    return zipfile.ZipFile(achados[0])


def ler_imagem(z: zipfile.ZipFile, nome: str) -> Image.Image:
    im = Image.open(io.BytesIO(z.read(nome)))
    im.load()
    return im


def modo_webp(im: Image.Image) -> Image.Image:
    tem_alfa = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    return im.convert("RGBA" if tem_alfa else "RGB")


def salvar(im: Image.Image, destino: Path, qualidade: int) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    modo_webp(im).save(destino, "WEBP", quality=qualidade, method=4)


def folha_de_contato(itens: list[tuple[str, Path]], saida: Path, colunas: int, celula: int) -> None:
    if not itens:
        return
    linhas = (len(itens) + colunas - 1) // colunas
    folha = Image.new("RGB", (colunas * celula, linhas * (celula + 18)), (40, 40, 40))
    lapis = ImageDraw.Draw(folha)
    for i, (rotulo, caminho) in enumerate(itens):
        x, y = (i % colunas) * celula, (i // colunas) * (celula + 18)
        mini = Image.open(caminho).convert("RGBA")
        mini.thumbnail((celula - 6, celula - 6))
        folha.paste(mini, (x + (celula - mini.width) // 2, y + (celula - mini.height) // 2), mini)
        lapis.text((x + 4, y + celula + 3), rotulo[: celula // 6], fill=(235, 235, 235))
    saida.parent.mkdir(parents=True, exist_ok=True)
    folha.save(saida, quality=85)


def importar_mapas(forcar: bool) -> tuple[list[dict], list[str]]:
    z = abrir_zip("map")
    nomes = {i.filename for i in z.infolist() if not i.is_dir()}
    usados, resultado = set(), []
    for m in ler_tabela_mapas():
        item = dict(m)
        versoes = [("jogadores", m["origem"], ASSETS / m["destino"])]
        if m["origem_mestre"]:
            mestre = Path(m["destino"])
            versoes.append(("mestre", m["origem_mestre"], ASSETS / mestre.parent / "mestre" / mestre.name))
        for versao, origem, destino in versoes:
            if origem not in nomes:
                item.setdefault("faltando", []).append(origem)
                continue
            usados.add(origem)
            if forcar or not destino.exists():
                salvar(ler_imagem(z, origem), destino, QUALIDADE_MAPA)
            with Image.open(destino) as im:
                item[f"pixels_{versao}"] = list(im.size)
            item[f"arquivo_{versao}"] = PREFIXO + destino.relative_to(ASSETS).as_posix()
        resultado.append(item)
        print(f"mapa {m['codigo']} {m['nome']}", flush=True)
    return resultado, sorted(nomes - usados)


def importar_tokens(forcar: bool) -> list[dict]:
    z = abrir_zip("token")
    resultado, vistos = [], {}
    for info in sorted(z.infolist(), key=lambda i: i.filename.lower()):
        if info.is_dir() or not info.filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            continue
        nome = Path(info.filename).stem
        arquivo = slug(nome) + ".webp"
        if arquivo in vistos:
            sys.exit(f"nomes de token colidem: '{vistos[arquivo]}' e '{info.filename}'")
        vistos[arquivo] = info.filename
        destino = ASSETS / "tokens" / arquivo
        if forcar or not destino.exists():
            salvar(ler_imagem(z, info.filename), destino, QUALIDADE_TOKEN)
        with Image.open(destino) as im:
            tamanho, alfa = list(im.size), im.mode == "RGBA"
        resultado.append({"nome": nome.lower(), "arquivo": PREFIXO + "tokens/" + arquivo,
                          "pixels": tamanho, "transparente": alfa})
    return resultado


def gravar_tokens_yaml(tokens: list[dict]) -> str:
    destino = RAIZ / "dados" / "tokens.yaml"
    if destino.exists():
        return "dados/tokens.yaml já existia e foi mantido"
    linhas = ["# nome do token (como no arquivo 01) -> arquivo no módulo"]
    linhas += [f"{json.dumps(t['nome'], ensure_ascii=False)}: {t['arquivo']}" for t in tokens]
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return "dados/tokens.yaml criado"


def gravar_relatorio(mapas: list[dict], sobras: list[str], tokens: list[dict]) -> Path:
    mestre = [m for m in mapas if "arquivo_mestre" in m]
    faltas = [(m["codigo"], f) for m in mapas for f in m.get("faltando", [])]
    diferentes = [m for m in mapas
                  if m.get("pixels_jogadores") and m["pixels_jogadores"] != m["pixels_previstos"]]
    tamanhos: dict[str, int] = {}
    for t in tokens:
        chave = "x".join(map(str, t["pixels"]))
        tamanhos[chave] = tamanhos.get(chave, 0) + 1

    r = ["# Relatório de importação dos zips", "",
         f"- Cenas oficiais na tabela 14.1: {len(mapas)}",
         f"- Mapas dos jogadores importados: {sum('arquivo_jogadores' in m for m in mapas)}",
         f"- Versões do Mestre importadas: {len(mestre)}",
         f"- Arquivos do zip de mapas sem uso: {len(sobras)}",
         f"- Arquivos da tabela ausentes no zip: {len(faltas)}",
         f"- Tokens importados: {len(tokens)}",
         f"- Tokens sem transparência: {sum(not t['transparente'] for t in tokens)}", ""]
    if sobras:
        r += ["## Sobras no zip de mapas", ""] + [f"- {s}" for s in sobras] + [""]
    if faltas:
        r += ["## Ausentes no zip", ""] + [f"- {c}: {f}" for c, f in faltas] + [""]
    r += ["## Mapas", "", "| Código | Cena | Jogadores (px) | Previsto no 01 | Mestre |", "|---|---|---|---|---|"]
    for m in mapas:
        real = "x".join(map(str, m.get("pixels_jogadores", []))) or "ausente"
        prev = "x".join(map(str, m["pixels_previstos"] or [])) or "?"
        r.append(f"| {m['codigo']} | {m['nome']} | {real} | {prev} | {'sim' if 'arquivo_mestre' in m else ''} |")
    r += ["", f"Mapas com tamanho diferente do previsto: {len(diferentes)}", "", "## Tokens por tamanho", "",
          "| Pixels | Quantidade |", "|---|---|"]
    r += [f"| {k} | {v} |" for k, v in sorted(tamanhos.items(), key=lambda kv: -kv[1])]
    saida = PREVIA / "relatorio-importacao.md"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("\n".join(r) + "\n", encoding="utf-8")
    return saida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    forcar = "--forcar" in sys.argv[1:]
    mapas, sobras = importar_mapas(forcar)
    tokens = importar_tokens(forcar)
    print(gravar_tokens_yaml(tokens))
    relatorio = gravar_relatorio(mapas, sobras, tokens)
    folha_de_contato([(f"{m['codigo']} {m['nome']}", ASSETS / m["destino"]) for m in mapas
                      if "arquivo_jogadores" in m], PREVIA / "contato-mapas.jpg", 8, 240)
    folha_de_contato([(t["nome"], ASSETS / "tokens" / Path(t["arquivo"]).name) for t in tokens],
                     PREVIA / "contato-tokens.jpg", 14, 110)
    print(f"{len(mapas)} cenas oficiais, {len(tokens)} tokens. Relatório: {relatorio.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
