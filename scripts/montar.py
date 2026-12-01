"""Junta dados, textos e imagens em fonte/: aventuras dos Atos 0 a 6.

Entradas: dados/texto/*.md, dados/paredes/*.yaml, dados/cenas.yaml, dados/mapas.yaml,
fonte/_comum/ (scripts/atores.py) e o documento 01 (guia do Mestre).

Uso:
    python scripts/montar.py
"""
import json
import re
import sys
from pathlib import Path

import ajustes
import andares
import markdown
import povoar
import retratos
import yaml
from PIL import Image

from documentos import ASSETS, MOD, Cena, aventura, journal, macro, pagina_texto, pasta, stats
from ids import doc_id
from importar_zips import ler_tabela_mapas

RAIZ = Path(__file__).resolve().parent.parent
MODULO = RAIZ / "modulo" / MOD
DOC01 = RAIZ / "entrada" / "docs" / "01-estrutura-modulo.md"
FONTE = RAIZ / "fonte"
Image.MAX_IMAGE_PIXELS = 120_000_000

retratos.aplicar()  # imagem de ficha dos nomeados com retrato novo (documento 05)
ATORES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (FONTE / "_comum" / "atores").glob("*.json")}
ITENS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (FONTE / "_comum" / "itens").glob("*.json")}
ITENS_ATOS = {p.stem: json.loads(p.read_text(encoding="utf-8"))
              for p in (FONTE / "_comum" / "itens-atos").glob("*.json")}
TESOURO_ATO1 = sorted(ITENS)
ITENS.update(ITENS_ATOS)
ATORES_APELIDOS = {"dwarf": "anao-escudo"}
PLAYLISTS = ["Cidade", "Estrada", "Ermo gelado", "Floresta", "Pântano", "Caverna", "Deserto", "Mar",
             "Salão de gigantes", "Combate", "Combate de chefe", "Dragão se aproxima", "Mistério", "Descanso"]


def sem_travessao(s: str) -> str:
    return s.replace(" — ", ", ").replace("—", ", ").replace("–", "-")


def md_para_html(texto: str) -> str:
    return markdown.markdown(sem_travessao(texto.strip()), extensions=["tables", "sane_lists"])


# ---------------------------------------------------------------- textos

def ler_textos() -> dict[str, dict]:
    """Lê dados/texto/*.md. Cabeçalho de journal: '# CODIGO | Nome | Pasta | jogadores|mestre'."""
    saida = {}
    for arquivo in sorted((RAIZ / "dados" / "texto").glob("*.md")):
        for bloco in re.split(r"^# ", arquivo.read_text(encoding="utf-8"), flags=re.M)[1:]:
            cabecalho, _, corpo = bloco.partition("\n")
            codigo, nome, _grupo, _publico = (c.strip() for c in cabecalho.split("|"))
            paginas = []
            for parte in re.split(r"^## ", corpo, flags=re.M)[1:]:
                titulo, _, texto = parte.partition("\n")
                m = re.match(r"(.*?)\s*\{#([\w-]+)\}\s*$", titulo)
                paginas.append((m.group(2), m.group(1), texto))
            saida[codigo] = {"nome": f"{codigo} {nome}", "paginas": paginas}
    return saida


def tabelas_do_doc01() -> dict[str, dict]:
    """Guia do Mestre a partir das seções 2, 3, 4, 5, 9 e 10 do documento 01."""
    texto = DOC01.read_text(encoding="utf-8")

    def secao(n: int) -> str:
        ini = texto.index(f"\n## {n}. ")
        fim = texto.find(f"\n## {n + 1}. ", ini)
        return texto[ini:fim]

    def partes(corpo: str, prefixo: str) -> list[tuple[str, str, str]]:
        saida = []
        for i, parte in enumerate(re.split(r"^### ", corpo, flags=re.M)[1:], 1):
            titulo, _, resto = parte.partition("\n")
            saida.append((f"{prefixo}{i}", sem_travessao(titulo.strip()), resto))
        return saida

    faccoes = secao(9)
    return {
        "J0.G1": {"nome": "J0.G1 Guia do Mestre: o drive", "paginas": partes(secao(2), "drive") + partes(secao(4), "nivel")},
        "J0.G2": {"nome": "J0.G2 Guia do Mestre: relógios", "paginas": partes(secao(3), "relogio")},
        "J0.G3": {"nome": "J0.G3 Guia do Mestre: pistas",
                  "paginas": [(f"rv{i:02d}", t, r) for i, (_, t, r) in enumerate(partes(secao(5), "rv"), 1)]},
        "J0.G4": {"nome": "J0.G4 Guia do Mestre: facções e PdMs",
                  "paginas": [("faccoes", "Facções", faccoes.split("\n", 3)[3])] + partes(secao(10), "pdm")},
    }


class Ligacoes:
    def __init__(self, journals: dict, cenas: dict):
        self.journals, self.cenas = journals, cenas

    def resolver(self, html: str) -> str:
        def troca(m: re.Match) -> str:
            tipo, chave, extra = m.group(1), m.group(2), m.group(3)
            if tipo == "ator":
                doc = ATORES[chave]
                return f"@UUID[Actor.{doc['_id']}]{{{extra or doc['name']}}}"
            if tipo == "item":
                doc = ITENS[chave]
                return f"@UUID[Item.{doc['_id']}]{{{extra or doc['name']}}}"
            if tipo == "jor":
                nome = self.journals[chave]["nome"] if chave in self.journals else chave
                return f"@UUID[JournalEntry.{doc_id('journal', chave)}]{{{extra or nome}}}"
            if tipo == "tab":
                return f"@UUID[RollTable.{doc_id('table', chave)}]{{{extra or chave}}}"
            if tipo == "cena":
                return f"@UUID[Scene.{doc_id('scene', chave)}]{{{extra or self.cenas.get(chave, chave)}}}"
            raise ValueError(f"ligação desconhecida: {m.group(0)}")
        return re.sub(r"\[\[(\w+):([^\]|]+)(?:\|([^\]]+))?\]\]", troca, html)


def montar_journal(codigo: str, dados: dict, ligacoes: Ligacoes, pasta_id: str, jogadores: bool = False) -> dict:
    paginas = []
    for ordem, (slug, titulo, texto) in enumerate(dados["paginas"], 1):
        # ligações antes do markdown, protegendo o '|' dentro de tabelas
        marcadas: list[str] = []

        def guardar(m):
            marcadas.append(m.group(0))
            return f"LIGACAO{len(marcadas) - 1}FIM"

        protegido = re.sub(r"\[\[[^\]]+\]\]", guardar, texto)
        html = md_para_html(protegido)
        html = re.sub(r"LIGACAO(\d+)FIM", lambda m: ligacoes.resolver(marcadas[int(m.group(1))]), html)
        pagina = pagina_texto(f"{codigo}|{slug}", sem_travessao(titulo), html, ordem)
        paginas.append(pagina)
    doc = journal(codigo, dados["nome"], paginas, pasta_id)
    if jogadores:
        doc["ownership"] = {"default": 0}
    return doc


def pagina_imagem(chave: str, nome: str, src: str, ordem: int) -> dict:
    return {"_id": doc_id("page", chave), "name": nome, "type": "image", "title": {"show": True, "level": 1},
            "src": src, "image": {"caption": ""}, "sort": ordem * 100000, "ownership": {"default": -1}}


# ---------------------------------------------------------------- cenas

def miniatura(codigo: str, src: str) -> str:
    destino = MODULO / "assets" / "thumbs" / f"{codigo.lower()}.webp"
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(MODULO / src[len(f"modules/{MOD}/"):]).convert("RGB")
    im.thumbnail((400, 400))
    im.save(destino, "WEBP", quality=80)
    return f"{ASSETS}/thumbs/{codigo.lower()}.webp"


def cena_de_imagem(codigo: str, nome: str, src: str, pasta_id: str) -> dict:
    with Image.open(MODULO / src[len(f"modules/{MOD}/"):]) as im:
        largura, altura = im.size
    cena = Cena(codigo, nome, largura, altura, miniatura=miniatura(codigo, src))
    cena.doc["grid"] = {"type": 0, "size": 100, "distance": 5, "units": "ft"}
    cena.doc["tokenVision"] = False
    cena.doc["fog"] = {"mode": 0}
    cena.doc["folder"] = pasta_id
    cena.nivel("terreo", "Térreo", src, 0, 20)
    return cena.doc


def cena_tatica(codigo: str, cfg: dict, mapas: dict, journals: dict, pasta_id: str) -> dict:
    info = mapas[codigo]["cena"]
    luz = cfg["luz"]
    pes = mapas[codigo]["pes_impresso"] / mapas[codigo]["subdivisao"]
    primeiro = f"{ASSETS}/{info['niveis'][0]['arquivo']}"
    cena = Cena(codigo, cfg["nome"], info["largura"], info["altura"], info["quadrado"], round(pes),
                luz["escuridao"], luz["global"], miniatura(codigo, primeiro))
    cena.doc["folder"] = pasta_id
    for n in info["niveis"]:
        cena.nivel(n["slug"], n["nome"], f"{ASSETS}/{n['arquivo']}", *n["elevacao"])

    arquivo = RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    paredes = yaml.safe_load(arquivo.read_text(encoding="utf-8")) if arquivo.is_file() else {"niveis": {}}
    maximo_x, maximo_y = info["quadrados"]
    prender = lambda ponto: (min(max(ponto[0], 0), maximo_x), min(max(ponto[1], 0), maximo_y))
    for nivel, dados in paredes["niveis"].items():
        for p in dados.get("paredes", []):
            for a, b in zip(p["caminho"], p["caminho"][1:]):
                if a != b:
                    cena.parede(p["tipo"], prender(a), prender(b), nivel)
        for l in dados.get("luzes", []) or []:
            cena.luz(l["em"], l["claro"], l["penumbra"], nivel, l.get("cor"), l.get("animacao"))
    for escada in paredes.get("escadas", []) or []:
        cena.escada(escada["retangulo"], escada["liga"])

    for nivel, tokens in cfg.get("tokens", {}).items():
        for linha in tokens:
            slug, x, y, *resto = linha
            ator = ATORES[ATORES_APELIDOS.get(slug, slug)]
            proto = ator["prototypeToken"]
            tamanho = resto[0] if resto else proto.get("width", 1)
            nome = resto[1] if len(resto) > 1 else ator["name"]
            cena.token(nome, proto["texture"]["src"], (x, y), nivel, ator["_id"],
                       proto.get("disposition", -1), True, tamanho)
            cena.doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
    for nivel, notas in cfg.get("notas", {}).items():
        for texto, jor, slug, x, y in notas:
            if slug not in {s for s, _, _ in journals[jor]["paginas"]}:
                raise ValueError(f"{codigo}: a página {jor}#{slug} não existe")
            cena.nota(texto, (x, y), nivel, doc_id("journal", jor), doc_id("page", f"{jor}|{slug}"))
    andares.aplicar(cena, codigo)
    povoar.aplicar(cena, codigo, ATORES)
    return cena.doc


# ---------------------------------------------------------------- aventuras

def cena_geral(codigo: str, cfg: dict, journals: dict, pasta_id: str) -> dict:
    """Mapa de cidade: vista geral com a escala da barra, sem visão de token."""
    src = f"{ASSETS}/{cfg['arquivo']}"
    with Image.open(MODULO / "assets" / cfg["arquivo"].removeprefix("assets/")) as im:
        largura, altura = im.size
    q, f = cfg["quadrado"], cfg["fator"]
    cena = Cena(codigo, cfg["nome"], largura, altura, q, cfg["distancia"], miniatura=miniatura(codigo, src))
    cena.doc["tokenVision"] = False
    cena.doc["fog"] = {"mode": 0}
    cena.doc["grid"]["alpha"] = 0
    cena.doc["folder"] = pasta_id
    cena.nivel("terreo", "Térreo", src, 0, 100)
    sq = lambda x, y: (x * f / q, y * f / q)
    for tipo, chave in (("parede", "paredes"), ("porta", "portas")):
        for caminho in cfg.get(chave, []):
            for a, b in zip(caminho, caminho[1:]):
                cena.parede(tipo, sq(*a), sq(*b), "terreo")
    for slug, x, y in cfg.get("tokens", []):
        ator = ATORES[slug]
        proto = ator["prototypeToken"]
        px, py = sq(x, y)
        cena.token(ator["name"], proto["texture"]["src"], (px - 0.25, py - 0.25), "terreo", ator["_id"],
                   proto.get("disposition", -1), True, 0.5)
        cena.doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
    jor = cfg["journal"]
    for texto, slug, x, y in cfg.get("notas", []):
        if slug not in {s for s, _, _ in journals[jor]["paginas"]}:
            raise ValueError(f"{codigo}: a página {jor}#{slug} não existe")
        cena.nota(texto, sq(x, y), "terreo", doc_id("journal", jor), doc_id("page", f"{jor}|{slug}"))
    return cena.doc


def atores_do_ato(n: int) -> list[str]:
    """Atores cuja pasta pertence ao ato (os demais são compartilhados de outro ato)."""
    categorias = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
                  "Elementais e construtos"]
    ids = {doc_id("folder", f"ator|ato{n}|{c}") for c in categorias}
    return sorted(s for s, a in ATORES.items() if a["folder"] in ids)


def atores_e_pastas(slugs: list[str], cenas: list[dict], docs_pastas: list[dict]) -> tuple[list[str], list[dict]]:
    """Soma os atores dos tokens das cenas e as pastas deles, mesmo que sejam de outro ato."""
    por_id = {a["_id"]: s for s, a in ATORES.items()}
    todos = list(dict.fromkeys(slugs + sorted({por_id[t["actorId"]] for c in cenas for t in c["tokens"]})))
    categorias = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
                  "Elementais e construtos"]
    conhecidas = {doc_id("folder", f"ator|ato{n}|{c}"): (n, c) for n in range(1, 8) for c in categorias}
    docs = {d["_id"]: d for d in docs_pastas}
    for slug in todos:
        ident = ATORES[slug]["folder"]
        if ident in docs or ident not in conhecidas:
            continue
        n, categoria = conhecidas[ident]
        raiz = pasta("Actor", "SKT", "Actor|SKT")
        ato = pasta("Actor", f"Ato {n}", f"Actor|Ato {n}", raiz["_id"]) if n < 7 else pasta(
            "Actor", "Corte das Escamas", "Actor|Corte", raiz["_id"])
        for d in (raiz, ato, pasta("Actor", categoria, f"ator|ato{n}|{categoria}", ato["_id"])):
            docs.setdefault(d["_id"], d)
    return todos, list(docs.values())


def tabela_faixas(chave: str, nome: str, dado: int, faixas: list, pasta_id: str, ordem: int = 0) -> dict:
    """faixas: [de, até, texto, ator ou None]."""
    resultados = []
    for i, (de, ate, texto, ator) in enumerate(faixas, 1):
        if ator:
            doc = ATORES[ator]
            texto = f"{texto} @UUID[Actor.{doc['_id']}]{{{doc['name']}}}"
        resultados.append({"_id": doc_id("result", f"{chave}|{i}"), "type": "text", "name": "",
                           "description": sem_travessao(texto), "img": "icons/svg/d20-black.svg",
                           "weight": ate - de + 1, "range": [de, ate], "drawn": False})
    return {"_id": doc_id("table", chave), "name": nome, "formula": f"1d{dado}", "replacement": True,
            "displayRoll": True, "folder": pasta_id, "sort": ordem, "ownership": {"default": 0},
            "results": resultados, "flags": {MOD: {"code": chave}}, "_stats": stats()}


def tabelas_ato3(pasta_id: str) -> list[dict]:
    dados = yaml.safe_load((RAIZ / "dados" / "tabelas.yaml").read_text(encoding="utf-8"))
    saida = []
    t01 = dados.pop("T-01")
    for i, terreno in enumerate(t01["terrenos"]):
        faixas = sorted([l[2 + i][0], l[2 + i][1], l[0], l[1]] for l in t01["linhas"] if l[2 + i])
        if [n for de, ate, *_ in faixas for n in range(de, ate + 1)] != list(range(1, 101)):
            raise ValueError(f"T-01 {terreno}: as faixas não cobrem 1 a 100 sem repetir")
        chave = f"T-01-{terreno.lower().split()[0]}"
        saida.append(tabela_faixas(chave, f"T-01 · {terreno}", 100, faixas, pasta_id, i))
    for codigo, d in dados.items():
        if [n for de, ate, *_ in d["resultados"] for n in range(de, ate + 1)] != list(range(1, d["dado"] + 1)):
            raise ValueError(f"{codigo}: as faixas não cobrem o dado")
        saida.append(tabela_faixas(codigo, d["nome"], d["dado"], d["resultados"], pasta_id, 10 + len(saida)))
    return saida


def atlas() -> tuple[dict, list]:
    """Journal J3.A a partir da tabela da seção 8 do documento 01, com as pistas da seção 5."""
    texto = DOC01.read_text(encoding="utf-8")
    secao = texto[texto.index("## 8. Atlas do Norte"):texto.index("## 9. Fac")]
    revelacoes = re.split(r"^### ", texto[texto.index("## 5. Listas"):texto.index("## 6. Os atos")], flags=re.M)[1:]
    paginas, locais = [], []
    for linha in secao.splitlines():
        if not re.match(r"\| *\d+ *\|", linha):
            continue
        n, nome, traducao, regiao, pdf, encontro, mapas = [c.strip() for c in linha.strip().strip("|").split("|")]
        pistas = [r.splitlines()[0] for r in revelacoes if re.search(r"\b" + re.escape(nome) + r"\b", r)]
        corpo = [f"*{traducao}*. {regiao}. Livro p. {pdf}."]
        if encontro:
            corpo.append(f"**Encontro.** {encontro}")
        if mapas:
            import mapas_c3
            corpo.append(f"**Mapas.** {mapas_c3.ligar_atlas(mapas)}")
        if pistas:
            corpo.append("**Pistas ligadas.**\n\n" + "\n".join(f"- {x}" for x in pistas))
        paginas.append((f"a{n}", nome, "\n\n".join(corpo)))
        locais.append((int(n), nome))
    return {"nome": "J3.A Atlas do Norte", "paginas": paginas}, locais


def cena_atlas(locais: list, pasta_id: str) -> dict:
    """Mapa The North com um pino por local do atlas. Barra de escala: 500 milhas = 1203 px."""
    src = f"{ASSETS}/maps/oficiais/s0-02-the-north-mapa-dos-jogadores.webp"
    cena = Cena("S3-01", "S3-01 · O Norte com o atlas", 4500, 1860, 120, 50, miniatura=miniatura("S3-01", src))
    cena.doc["grid"].update(units="mi", alpha=0)
    cena.doc["tokenVision"] = False
    cena.doc["fog"] = {"mode": 0}
    cena.doc["folder"] = pasta_id
    cena.nivel("terreo", "Térreo", src, 0, 100)
    pinos = yaml.safe_load((RAIZ / "dados" / "atlas_pinos.yaml").read_text(encoding="utf-8"))
    sem = []
    for n, nome in locais:
        if nome not in pinos:
            sem.append(nome)
            continue
        telha, x, y = pinos[nome]
        telha = str(telha)
        if telha == "m":
            px, py = x * 3, y * 3
        else:
            px = {"0": 1500, "1": 2500, "2": 3500}[telha[0]] + x / 1.4
            py = (0 if telha[1] == "a" else 930) + y / 1.4
        cena.nota(nome, (px / 120, py / 120), "terreo", doc_id("journal", "J3.A"), doc_id("page", f"J3.A|a{n}"))
        cena.doc["notes"][-1].update(iconSize=32, fontSize=20)
    if sem:
        print("atlas sem pino:", ", ".join(sem))
    return cena.doc


def com_imagem(doc: dict, codigo: str, nome: str, arquivo: str) -> dict:
    """Insere a página de imagem do handout se a arte já existir."""
    if (MODULO / "assets" / arquivo).is_file():
        doc["pages"].insert(0, pagina_imagem(f"{codigo}|imagem", nome, f"{ASSETS}/{arquivo}", 0))
    else:
        print(f"{codigo}: arte ainda não gerada ({arquivo})")
    return doc


def pastas(ato: str, tipos: dict[str, list[str]]) -> tuple[list[dict], dict]:
    """Pastas SKT / Ato N / categoria. Devolve os documentos e o id por (tipo, categoria)."""
    docs, ids = [], {}
    for tipo, categorias in tipos.items():
        raiz = pasta(tipo, "SKT", f"{tipo}|SKT")
        filho = pasta(tipo, ato, f"{tipo}|{ato}", raiz["_id"])
        docs += [raiz, filho]
        ids[tipo] = filho["_id"]
        for categoria in categorias:
            numero = ato.split()[-1]
            chave = f"ator|ato{numero}|{categoria}" if tipo == "Actor" else f"item|ato{numero}|{categoria}"
            doc = pasta(tipo, categoria, chave, filho["_id"])
            docs.append(doc)
    return docs, ids


def itens_citados(textos: dict, journals: list[str]) -> list[str]:
    citados = set()
    for codigo in journals:
        for _slug, _titulo, texto in textos[codigo]["paginas"]:
            citados.update(re.findall(r"\[\[item:([^\]|]+)", texto))
    return sorted(citados & set(ITENS_ATOS))


def com_itens(colecoes: dict, textos: dict, journals: list[str]) -> dict:
    """Soma à aventura os itens citados nos journals e a pasta deles."""
    citados = itens_citados(textos, journals)
    if not citados:
        return colecoes
    raiz = pasta("Item", "SKT", "Item|SKT")
    folha = pasta("Item", "Apêndice B e suplemento", "item|apendice", raiz["_id"])
    existentes = {d["_id"] for d in colecoes["folders"]}
    colecoes["folders"] = colecoes["folders"] + [d for d in (raiz, folha) if d["_id"] not in existentes]
    colecoes["items"] = colecoes.get("items", []) + [f"../_comum/itens-atos/{s}.json" for s in citados]
    return colecoes


def gravar(pacote: str, doc: dict) -> None:
    destino = FONTE / pacote / f"{pacote}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def playlist(nome: str, pasta_id: str) -> dict:
    return {"_id": doc_id("playlist", nome), "name": nome, "mode": 0, "sounds": [], "playing": False,
            "folder": pasta_id, "ownership": {"default": 0}, "_stats": stats()}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    mapas = yaml.safe_load((RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))
    cenas_cfg = yaml.safe_load((RAIZ / "dados" / "cenas.yaml").read_text(encoding="utf-8"))
    textos = ler_textos() | tabelas_do_doc01()
    nomes_cenas = {c: v["nome"] for c, v in cenas_cfg.items()}
    nomes_cenas |= {"S0-01": "S0-01 · Abertura", "S0-02": "S0-02 · O Norte"}
    textos["H-01"] = {"nome": "H-01 Mapa do Norte", "paginas": [("texto", "Sobre o mapa", "O Norte, como os viajantes o conhecem.")]}
    textos["H-02"] = {"nome": "H-02 Placa de Nightstone", "paginas": [("texto", "O que se lê", (
        "Três setas de madeira gastas pelo tempo:\n\n- **Nightstone**: siga em frente.\n"
        "- **Floresta Ardeep**: ao norte. Alguém riscou: não entre.\n- **Caminho do Comércio**: ao sul."))]}
    relogios = [("Crânios de Ayla", 6), ("Pacto das Escamas", 6), ("Fúria: Guh", 4), ("Fúria: Kayalithica", 4),
                ("Fúria: Storvald", 4), ("Fúria: Zalto", 4), ("Fúria: Sansuri", 4), ("Trono em Ruínas", 6),
                ("Maré do Kraken", 4)]
    textos["J0.R"] = {"nome": "Painel de Relógios", "paginas": [("painel", "Relógios", (
        "Use a macro Painel de Relógios para marcar.\n\n| Relógio | Segmentos |\n|---|---|\n"
        + "\n".join(f"| {n} | {'○' * m} |" for n, m in relogios)))]}
    lig = Ligacoes(textos, nomes_cenas)

    # ---- Ato 0
    docs_pastas, ids = pastas("Ato 0", {"JournalEntry": [], "Scene": [], "Macro": [], "Playlist": [], "RollTable": []})
    journals = [montar_journal(c, textos[c], lig, ids["JournalEntry"])
                for c in ("J0.1", "J0.2", "J0.3", "J0.4", "J0.G1", "J0.G2", "J0.G3", "J0.G4", "J0.G5", "J0.R")]
    h01 = montar_journal("H-01", textos["H-01"], lig, ids["JournalEntry"])
    h01["pages"].insert(0, pagina_imagem("H-01|imagem", "Mapa do Norte",
                        f"{ASSETS}/maps/oficiais/s0-02-the-north-mapa-dos-jogadores.webp", 0))
    cenas = [cena_de_imagem("S0-01", nomes_cenas["S0-01"], f"{ASSETS}/art/capas/capa-ato0.webp", ids["Scene"]),
             cena_de_imagem("S0-02", nomes_cenas["S0-02"],
                            f"{ASSETS}/maps/oficiais/s0-02-the-north-mapa-dos-jogadores.webp", ids["Scene"])]
    macros = [macro("M-01", "M-01 Painel de Relógios", (RAIZ / "scripts" / "macros" / "M-01.js").read_text(encoding="utf-8"), ids["Macro"]),
              macro("M-03", "M-03 Pista entregue", (RAIZ / "scripts" / "macros" / "M-03.js").read_text(encoding="utf-8"), ids["Macro"])]
    ato0 = aventura("ato0", "SKT 0: Sessão Zero e Guia",
                    "<p>Importe primeiro. Guia do jogador, guia do Mestre, relógios, pistas e o mapa do Norte.</p>", 0,
                    folders=docs_pastas, journal=journals + [h01], scenes=cenas, macros=macros,
                    playlists=[playlist(n, ids["Playlist"]) for n in PLAYLISTS],
                    tables=[t for t in tabelas_ato3(ids["RollTable"]) if t["flags"][MOD]["code"] == "T-04"])
    ato0["img"] = f"{ASSETS}/art/capas/capa-ato0.webp"
    ato0["caption"] = "<p>Preparação</p>"
    gravar("skt-ato0", ato0)

    # ---- Ato 1
    categorias = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
                  "Elementais e construtos"]
    docs_pastas, ids = pastas("Ato 1", {"Actor": categorias, "Item": ["Tesouro"], "JournalEntry": [], "Scene": []})
    journals = [montar_journal(f"J1.{i}", textos[f"J1.{i}"], lig, ids["JournalEntry"]) for i in range(1, 9)]
    h02 = montar_journal("H-02", textos["H-02"], lig, ids["JournalEntry"])
    h02["pages"].insert(0, pagina_imagem("H-02|imagem", "Placa", f"{ASSETS}/art/handouts/h-02-placa.webp", 0))
    cenas = [cena_tatica(c, cenas_cfg[c], mapas, textos, ids["Scene"]) for c in ("S1-01", "S1-02", "S1-03")]
    slugs1, docs_pastas = atores_e_pastas(atores_do_ato(1), cenas, docs_pastas)
    ato1 = aventura("ato1", "SKT 1: A Grande Agitação",
                    "<p>Níveis 1 a 5. Comece por J1.1. Cenas: Nightstone, Dripping Caves e a torre de Zephyros. "
                    "Os tokens entram escondidos.</p>", 100,
                    folders=docs_pastas,
                    actors=[f"../_comum/atores/{s}.json" for s in slugs1],
                    items=[f"../_comum/itens/{s}.json" for s in TESOURO_ATO1],
                    journal=journals + [h02], scenes=cenas)
    ato1["img"] = f"{ASSETS}/art/capas/capa-ato1.webp"
    ato1["caption"] = "<p>Níveis 1 a 5</p>"
    gravar("skt-ato1", ato1)
    # ---- Ato 2
    textos["H-07"] = {"nome": "H-07 Convite de Amphail", "paginas": [("texto", "Convite", (
        "> Sua presença alegraria nossa mesa. Haverá vinho, caça e boas histórias na praça de Amphail, "
        "no dia do aniversário. Traga seus amigos e deixe as espadas na porta."))]}
    textos["H-11"] = {"nome": "H-11 Cartaz de procurado", "paginas": [("texto", "Cartaz", (
        "> **PROCURADO VIVO.** Worvil, anão de cabelos escuros e olhar febril, por banditismo. "
        "Recompensa paga pela cidade de Mirabar."))]}
    lig = Ligacoes(textos, nomes_cenas)
    cidades = yaml.safe_load((RAIZ / "dados" / "cidades.yaml").read_text(encoding="utf-8"))
    nomes_cenas |= {c: v["nome"] for c, v in cidades.items()}
    docs_pastas, ids = pastas("Ato 2", {"Actor": categorias, "JournalEntry": [], "Scene": []})
    compartilhados = sorted({t[0] for c in cidades.values() for t in c["tokens"]} - set(atores_do_ato(2)))
    usadas = {ATORES[s]["folder"] for s in compartilhados}
    extra, _ = pastas("Ato 1", {"Actor": categorias})
    existentes = {d["_id"] for d in docs_pastas}
    raizes = {d["_id"] for d in extra if d["name"] in ("SKT", "Ato 1")}
    docs_pastas += [d for d in extra if d["_id"] not in existentes and (d["_id"] in usadas or d["_id"] in raizes)]
    journals = [montar_journal(c, textos[c], lig, ids["JournalEntry"])
                for c in ("J2.0", "J2.1", "J2.2", "J2.3", "J2.4", "J2.5")]
    handouts = [com_imagem(montar_journal(c, textos[c], lig, ids["JournalEntry"]), c, textos[c]["nome"], a)
                for c, a in (("H-07", "art/handouts/h-07-convite-amphail.webp"), ("H-11", "art/handouts/h-11-procurado.webp"))]
    cenas = [cena_geral(c, v, textos, ids["Scene"]) for c, v in cidades.items()]
    extras2 = com_itens({"folders": docs_pastas}, textos, ["J2.0", "J2.1", "J2.2", "J2.3", "J2.4", "J2.5"])
    docs_pastas = extras2["folders"]
    ato2 = aventura("ato2", "SKT 2: Rumores",
                    "<p>Níveis 5 a 6. Comece por J2.0. Três cidades como mapas gerais; os tokens entram escondidos.</p>",
                    200, folders=docs_pastas,
                    actors=[f"../_comum/atores/{s}.json" for s in atores_do_ato(2) + compartilhados],
                    journal=journals + handouts, scenes=cenas, items=extras2.get("items", []))
    if (MODULO / "assets" / "art" / "capas" / "capa-ato2.webp").is_file():
        ato2["img"] = f"{ASSETS}/art/capas/capa-ato2.webp"
    ato2["caption"] = "<p>Níveis 5 a 6</p>"
    gravar("skt-ato2", ato2)

    # ---- Ato 3
    textos["J3.A"], locais = atlas()
    cartas3 = {
        "H-06": ("H-06 Cartaz de Beliard", "h-06-cartaz-beliard",
                 "> **PROCURAM-SE AVENTUREIROS.** O gado some à noite e voltam só as pegadas. Quinhentas peças de ouro "
                 "para quem achar o covil dos gigantes. Falar com os fazendeiros de Beliard."),
        "H-08": ("H-08 Lenço com a runa stig", "h-08-lenco-stig",
                 "Um lenço amarelo, grande demais para um humano, com uma runa que lembra um sol."),
        "H-10": ("H-10 Mensagem no dirigível", "h-10-mensagem-klauth",
                 "> Um presente para quem anda matando gigantes. Usem bem. Um dia cobrarei a gentileza. K."),
        "H-12": ("H-12 Mapa de Harshnag", "h-12-mapa-harshnag",
                 "Um couro riscado por Harshnag, com montanhas e os montes que ele quer que o grupo visite."),
    }
    for c, (nome, _, texto) in cartas3.items():
        textos[c] = {"nome": nome, "paginas": [("texto", "Texto", texto)]}
    lig = Ligacoes(textos, nomes_cenas)
    cfg3 = yaml.safe_load((RAIZ / "dados" / "cenas3.yaml").read_text(encoding="utf-8"))
    nomes_cenas |= {c: v["nome"] for c, v in cfg3.items()}
    nomes_cenas |= {"S3-14": "S3-14 · Everlund", "S3-15": "S3-15 · Rede de teleporte dos Harpers"}
    docs_pastas, ids = pastas("Ato 3", {"Actor": categorias, "JournalEntry": [], "Scene": [], "RollTable": [],
                                        "Macro": []})
    numeros = {nome: n for n, nome in locais}
    for cfg in cfg3.values():
        for lista in cfg.get("notas", {}).values():
            for nota in lista:
                if nota[1] == "J3.A":
                    nota[2] = f"a{numeros[nota[2]]}"
    journals = [montar_journal(c, textos[c], lig, ids["JournalEntry"])
                for c in ("J3.1", "J3.2", "J3.A", "J3.4", "J3.5", "J3.6", "J3.7", "J3.8", "J3.9", "J3.10",
                          "J3.11", "J3.12")]
    journals += [com_imagem(montar_journal(c, textos[c], lig, ids["JournalEntry"]), c, textos[c]["nome"],
                            f"art/handouts/{a}.webp") for c, (_, a, _) in cartas3.items()]
    cenas = [cena_atlas(locais, ids["Scene"])]
    cenas += [cena_tatica(c, v, mapas, textos, ids["Scene"]) for c, v in cfg3.items()]
    for codigo, arquivo in (("S3-14", "s3-14-everlund"), ("S3-15", "s3-15-harper-teleportation-network")):
        cenas.append(cena_de_imagem(codigo, nomes_cenas[codigo], f"{ASSETS}/maps/oficiais/{arquivo}.webp", ids["Scene"]))
    tabelas = tabelas_ato3(ids["RollTable"])
    m02 = macro("M-02", "M-02 Trecho de viagem",
                (RAIZ / "scripts" / "macros" / "M-02.js").read_text(encoding="utf-8"), ids["Macro"])
    extras3 = com_itens({"folders": docs_pastas}, textos,
                        ["J3.1", "J3.2", "J3.4", "J3.5", "J3.6", "J3.7", "J3.8", "J3.9", "J3.10", "J3.11", "J3.12"])
    docs_pastas = extras3["folders"]
    slugs3, docs_pastas = atores_e_pastas(atores_do_ato(3), cenas, docs_pastas)
    ato3 = aventura("ato3", "SKT 3: Fronteira Selvagem",
                    "<p>Níveis 6 a 7. Atlas, tabelas, montes espirituais, Eye of the All-Father e dirigível.</p>",
                    300, folders=docs_pastas,
                    actors=[f"../_comum/atores/{s}.json" for s in slugs3],
                    journal=journals, scenes=cenas, tables=tabelas, macros=[m02], items=extras3.get("items", []))
    everlund = next(c for c in cenas if c["name"].startswith("S3-14"))
    pagina = f"a{numeros['Everlund']}"
    everlund["notes"].append({
        "_id": doc_id("note", "S3-14|everlund"), "entryId": doc_id("journal", "J3.A"),
        "pageId": doc_id("page", f"J3.A|{pagina}"), "text": "Everlund", "x": 2000, "y": 1700,
        "levels": [everlund["levels"][0]["_id"]], "texture": {"src": "icons/svg/book.svg"}, "iconSize": 40,
        "fontSize": 28, "global": False})
    ato3["scenes"] = cenas
    if (MODULO / "assets" / "art" / "capas" / "capa-ato3.webp").is_file():
        ato3["img"] = f"{ASSETS}/art/capas/capa-ato3.webp"
    ato3["caption"] = "<p>Níveis 6 a 7</p>"
    gravar("skt-ato3", ato3)
    print(f"ato3: {len(tabelas)} tabelas, {len(textos['J3.A']['paginas'])} locais no atlas, "
          f"{len(cenas[0]['notes'])} pinos")

    # ---- 100 mapas do Capítulo 3
    import mapas_c3
    mapas_c3.montar(MODULO, RAIZ, DOC01.read_text(encoding="utf-8"))

    # ---- Arcos de dragão
    import atos_dragoes
    atos_dragoes.montar(textos, nomes_cenas)

    # ---- Atos 4 a 6
    import atos456
    demais = [c for d in atos456.montar(textos, nomes_cenas) for c in d["scenes"]]

    for c in ato0["scenes"] + ato1["scenes"] + ato2["scenes"] + ato3["scenes"] + demais:
        print(f"{c['name']}: {len(c['walls'])} paredes, {len(c['lights'])} luzes, {len(c['tokens'])} tokens, {len(c['notes'])} notas")
    print(f"journals: ato0 {len(ato0['journal'])}, ato1 {len(ato1['journal'])}")
    ajustes.aplicar_tudo()


if __name__ == "__main__":
    sys.modules["montar"] = sys.modules[__name__]  # atos456 importa este módulo
    main()
