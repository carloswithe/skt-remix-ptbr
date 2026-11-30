"""Mede a grade impressa de um mapa oficial e gera a prévia para aprovação.

A configuração está em dados/mapas.yaml. A imagem é lida direto do zip.

Uso:
    python scripts/grade.py previa S1-02
    python scripts/grade.py previa S1-02 --pontos 812,640 2632,1900
        (dois cruzamentos da grade impressa, para corrigir a medida à mão)
    python scripts/grade.py aplicar S1-02
        (só depois da aprovação: corta, redimensiona e grava as imagens da cena)

Saídas:
    previa/grade/<codigo>.png        mapa inteiro com a grade calculada
    previa/grade/<codigo>-zoom.jpg   recortes em tamanho real
    previa/grade/<codigo>.json       medida usada depois da aprovação
"""
import argparse
import json
import math
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from importar_zips import ASSETS, abrir_zip, ler_imagem, ler_tabela_mapas

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "previa" / "grade"
COR_IMPRESSA, COR_SUB = (255, 0, 200), (255, 230, 0)


def perfil(cinza: Image.Image, eixo: str) -> list[float]:
    """Resposta a linhas finas: média por coluna (eixo x) ou por linha (eixo y)."""
    raio = (4, 0) if eixo == "x" else (0, 4)
    alta = ImageChops.difference(cinza, cinza.filter(ImageFilter.BoxBlur(raio))).convert("F")
    w, h = alta.size
    tira = alta.resize((w, 1) if eixo == "x" else (1, h), Image.Resampling.BOX)
    valores = list(tira.get_flattened_data())
    # corta picos de bordas de parede e rótulos, que dominariam a média das linhas da grade
    teto = sorted(valores)[int(len(valores) * 0.97)]
    media = sum(valores) / len(valores)
    return [min(v, teto) - media for v in valores]


def pente(valores: list[float], periodo: float) -> tuple[float, float]:
    """Melhor deslocamento para um período: (pontuação, deslocamento)."""
    melhor = (-1e9, 0.0)
    o = 0.0
    n = len(valores) - 1
    while o < periodo:
        soma, dentes, p = 0.0, 0, o
        while p < n:
            i = int(p)
            soma += valores[i] + (valores[i + 1] - valores[i]) * (p - i)
            dentes += 1
            p += periodo
        if dentes and soma / dentes > melhor[0]:
            melhor = (soma / dentes, o)
        o += 0.5
    return melhor


def medir(im: Image.Image, regioes: dict, previsto: float) -> dict:
    cinza = im.convert("L")
    perfis = {nome: (perfil(cinza.crop(tuple(c)), "x"), perfil(cinza.crop(tuple(c)), "y"))
              for nome, c in regioes.items()}

    def pontuar(p: float) -> float:
        return sum(pente(px, p)[0] + pente(py, p)[0] for px, py in perfis.values())

    grosso = [previsto * 0.9 + i * 0.1 for i in range(int(previsto * 0.2 / 0.1) + 1)]
    notas = {p: pontuar(p) for p in grosso}
    topo = max(notas, key=notas.get)
    fino = [topo - 0.1 + i * 0.01 for i in range(21)]
    notas_finas = {p: pontuar(p) for p in fino}
    periodo = max(notas_finas, key=notas_finas.get)

    # confiança: quanto o pico se destaca do segundo melhor período distante dele
    outros = [n for p, n in notas.items() if abs(p - periodo) > 1.5]
    confianca = notas_finas[periodo] / max(outros) if outros and max(outros) > 0 else float("inf")

    deslocamentos = {}
    for nome, (px, py) in perfis.items():
        x1, y1 = regioes[nome][0], regioes[nome][1]
        deslocamentos[nome] = [round((x1 + pente(px, periodo)[1]) % periodo, 2),
                               round((y1 + pente(py, periodo)[1]) % periodo, 2)]
    return {"periodo": round(periodo, 2), "confianca": round(min(confianca, 99), 2),
            "deslocamentos": deslocamentos}


def por_pontos(p1, p2, previsto: float, regioes: dict) -> dict:
    n = max(round(abs(p2[0] - p1[0]) / previsto), round(abs(p2[1] - p1[1]) / previsto))
    if not n:
        sys.exit("os dois cruzamentos precisam estar afastados ao menos um quadrado")
    dist_x, dist_y = abs(p2[0] - p1[0]), abs(p2[1] - p1[1])
    nx, ny = round(dist_x / previsto), round(dist_y / previsto)
    periodo = (dist_x + dist_y) / (nx + ny)
    d = [round(p1[0] % periodo, 2), round(p1[1] % periodo, 2)]
    return {"periodo": round(periodo, 2), "confianca": None, "deslocamentos": {nome: d for nome in regioes}}


def desenhar(im: Image.Image, regioes: dict, medida: dict, sub: int) -> Image.Image:
    tela = im.convert("RGB")
    lapis = ImageDraw.Draw(tela)
    p = medida["periodo"]
    for nome, caixa in regioes.items():
        x1, y1, x2, y2 = caixa
        dx, dy = medida["deslocamentos"][nome]
        for eixo, desl, ini, fim in (("x", dx, x1, x2), ("y", dy, y1, y2)):
            passo = p / sub
            k = math.ceil((ini - desl) / passo)
            while desl + k * passo <= fim:
                pos = desl + k * passo
                impressa = k % sub == 0
                linha = [(pos, y1), (pos, y2)] if eixo == "x" else [(x1, pos), (x2, pos)]
                lapis.line(linha, fill=COR_IMPRESSA if impressa else COR_SUB, width=2 if impressa else 1)
                k += 1
    return tela


def folha_de_zoom(tela: Image.Image, regioes: dict, rotulo: str) -> Image.Image:
    lado, recortes = 520, []
    for nome, (x1, y1, x2, y2) in regioes.items():
        l = min(lado, x2 - x1, y2 - y1)
        pontos = [("centro", (x1 + x2 - l) // 2, (y1 + y2 - l) // 2)]
        if len(regioes) == 1:
            pontos = [("noroeste", x1 + (x2 - x1) // 8, y1 + (y2 - y1) // 8),
                      ("nordeste", x2 - (x2 - x1) // 8 - l, y1 + (y2 - y1) // 8),
                      ("sudoeste", x1 + (x2 - x1) // 8, y2 - (y2 - y1) // 8 - l),
                      ("sudeste", x2 - (x2 - x1) // 8 - l, y2 - (y2 - y1) // 8 - l)]
        for onde, x, y in pontos:
            recortes.append((f"{rotulo} {nome} {onde}",
                             tela.crop((x, y, x + l, y + l)).resize((lado, lado), Image.Resampling.LANCZOS)))
    colunas = 2 if len(recortes) == 4 else len(recortes)
    linhas = math.ceil(len(recortes) / colunas)
    folha = Image.new("RGB", (colunas * (lado + 10), linhas * (lado + 36)), (30, 30, 30))
    lapis = ImageDraw.Draw(folha)
    fonte = ImageFont.load_default(size=22)
    for i, (texto, recorte) in enumerate(recortes):
        x, y = (i % colunas) * (lado + 10), (i // colunas) * (lado + 36)
        lapis.text((x + 4, y + 4), texto.replace("_", " "), font=fonte, fill=(240, 240, 240))
        folha.paste(recorte, (x, y + 32))
    return folha


def previa(codigo: str, pontos) -> None:
    cfg = yaml.safe_load((RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))[codigo]
    mapa = next(m for m in ler_tabela_mapas() if m["codigo"] == codigo)
    im = ler_imagem(abrir_zip("map"), mapa["origem"]).convert("RGB")
    regioes = cfg["regioes"]
    if pontos:
        medida = por_pontos(pontos[0], pontos[1], cfg["previsto"], regioes)
    else:
        medida = medir(im, regioes, cfg["previsto"])
    sub = cfg["subdivisao"]
    quadrado = medida["periodo"] / sub
    escala = cfg["px_final"] / quadrado
    medida.update(quadrado_foundry_origem=round(quadrado, 2), escala=round(escala, 4),
                  tamanho_aproximado=[round(im.width * escala), round(im.height * escala)])

    SAIDA.mkdir(parents=True, exist_ok=True)
    tela = desenhar(im, regioes, medida, sub)
    folha_de_zoom(tela, regioes, codigo).save(SAIDA / f"{codigo}-zoom.jpg", quality=90)
    tela.thumbnail((3000, 3000))
    tela.save(SAIDA / f"{codigo}.png")
    (SAIDA / f"{codigo}.json").write_text(json.dumps(medida, indent=2) + "\n", encoding="utf-8")
    print(f"{codigo}: {json.dumps(medida)}")


def recortar(im: Image.Image, medida: dict, regiao: str, origem_uv, tamanho_uv, desloc_uv, px: int,
             fundo=None, caixa=None) -> Image.Image:
    """Monta uma tela de tamanho_uv quadrados. origem_uv é o canto, em quadrados a partir do
    deslocamento da região; desloc_uv soma quadrados para alinhar andares entre si."""
    q = medida["quadrado_foundry_origem"]
    dx, dy = medida["deslocamentos"][regiao]
    x1 = dx + (origem_uv[0] - desloc_uv[0]) * q
    y1 = dy + (origem_uv[1] - desloc_uv[1]) * q
    largura, altura = tamanho_uv[0] * px, tamanho_uv[1] * px
    if caixa is None:
        return im.resize((largura, altura), Image.Resampling.LANCZOS,
                         box=(x1, y1, x1 + tamanho_uv[0] * q, y1 + tamanho_uv[1] * q))
    tela = Image.new("RGB", (largura, altura), tuple(fundo))
    escala = px / q
    destino = (round((caixa[0] - x1) * escala), round((caixa[1] - y1) * escala),
               round((caixa[2] - x1) * escala), round((caixa[3] - y1) * escala))
    parte = im.resize((destino[2] - destino[0], destino[3] - destino[1]), Image.Resampling.LANCZOS, box=caixa)
    tela.paste(parte, destino[:2])
    return tela


def aplicar(codigo: str) -> None:
    caminho_cfg = RAIZ / "dados" / "mapas.yaml"
    todos = yaml.safe_load(caminho_cfg.read_text(encoding="utf-8"))
    cfg = todos[codigo]
    medida_json = SAIDA / f"{codigo}.json"
    if medida_json.exists():
        cfg["medida"] = json.loads(medida_json.read_text(encoding="utf-8"))
    medida = cfg.get("medida") or sys.exit(f"{codigo}: rode a prévia antes")
    mapa = next(m for m in ler_tabela_mapas() if m["codigo"] == codigo)
    im = ler_imagem(abrir_zip("map"), mapa["origem"]).convert("RGB")
    destino = ASSETS / mapa["destino"]
    px, q = cfg["px_final"], medida["quadrado_foundry_origem"]
    niveis = []
    if "andares" in cfg:
        u0, v0, u1, v1 = cfg["tela"]
        tamanho = (u1 - u0, v1 - v0)
        for i, andar in enumerate(cfg["andares"], 1):
            saida = destino.with_name(f"{destino.stem}-{i}.webp")
            tela = recortar(im, medida, andar["regiao"], (u0, v0), tamanho, andar["alinhar"], px,
                            fundo=cfg.get("fundo"), caixa=andar.get("caixa"))
            tela.save(saida, "WEBP", quality=90)
            niveis.append({"slug": andar["regiao"], "nome": andar["nome"], "elevacao": andar["elevacao"],
                           "arquivo": saida.relative_to(ASSETS).as_posix()})
    else:
        dx, dy = medida["deslocamentos"][next(iter(cfg["regioes"]))]
        # corta a sobra para a grade começar no canto (0,0)
        sobra_x, sobra_y = dx % q, dy % q
        tamanho = (int((im.width - sobra_x) / q), int((im.height - sobra_y) / q))
        tela = im.resize((tamanho[0] * px, tamanho[1] * px), Image.Resampling.LANCZOS,
                         box=(sobra_x, sobra_y, sobra_x + tamanho[0] * q, sobra_y + tamanho[1] * q))
        tela.save(destino, "WEBP", quality=90)
        niveis.append({"slug": "terreo", "nome": "Térreo", "elevacao": [0, 10],
                       "arquivo": destino.relative_to(ASSETS).as_posix()})
    cfg["cena"] = {"quadrado": px, "quadrados": list(tamanho),
                   "largura": tamanho[0] * px, "altura": tamanho[1] * px, "niveis": niveis}
    cabecalho = "".join(l for l in caminho_cfg.read_text(encoding="utf-8").splitlines(True) if l.startswith("#"))
    caminho_cfg.write_text(cabecalho + yaml.safe_dump(todos, allow_unicode=True, sort_keys=False,
                                                      default_flow_style=None, width=110), encoding="utf-8", newline="\n")
    print(f"{codigo}: {cfg['cena']['largura']}x{cfg['cena']['altura']} px, {tamanho[0]}x{tamanho[1]} quadrados, "
          f"{len(niveis)} nível(is)")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("acao", choices=["previa", "aplicar"])
    ap.add_argument("codigos", nargs="+")
    ap.add_argument("--pontos", nargs=2, metavar="X,Y",
                    type=lambda s: tuple(float(v) for v in s.split(",")))
    args = ap.parse_args()
    for codigo in args.codigos:
        if args.acao == "previa":
            previa(codigo, args.pontos)
        else:
            aplicar(codigo)


if __name__ == "__main__":
    main()
