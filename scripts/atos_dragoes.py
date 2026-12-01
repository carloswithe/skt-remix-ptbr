"""Aventuras dos seis arcos de dragão (compêndio skt-dragoes). Chamado por scripts/montar.py.

Entradas: dados/dragoes.yaml, dados/texto/J7.md, dados/paredes/D-xx.yaml, fonte/_comum/itens-dragoes.
"""
import json
import re

import yaml

import mapas_c3
import montar as m
from documentos import ASSETS, MOD, Cena, aventura, macro, pasta
from ids import doc_id

PACOTE = "skt-dragoes"
CATEGORIAS = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
              "Elementais e construtos"]
COMUM_ITENS = m.FONTE / "_comum" / "itens-dragoes"


def cena(codigo: str, cfg: dict, journal_cod: str, pasta_id: str) -> dict:
    arquivo = next((m.MODULO / "assets" / "maps" / "dragoes").glob(f"{codigo.lower()}-*.webp"))
    src = f"{ASSETS}/maps/dragoes/{arquivo.name}"
    with m.Image.open(arquivo) as im:
        largura, altura = im.size
        luz = mapas_c3.focos(im.convert("RGB"), (largura // 100, altura // 100)) if cfg["luz"] in "NE" else []
    escuridao, global_ = mapas_c3.LUZ[cfg["luz"]]
    c = Cena(codigo, f"{codigo} · {cfg['nome']}", largura, altura, 100, 5, escuridao, global_,
             m.miniatura(codigo, src))
    c.doc["folder"] = pasta_id
    c.nivel("terreo", "Térreo", src, 0, 20)
    colunas, linhas = largura // 100, altura // 100
    paredes = m.RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    if paredes.is_file():
        for p in yaml.safe_load(paredes.read_text(encoding="utf-8"))["niveis"]["terreo"]["paredes"] or []:
            for a, b in zip(p["caminho"], p["caminho"][1:]):
                if a != b:
                    c.parede(p["tipo"], a, b, "terreo")
    for x, y, cor in luz:
        c.luz((x, y), 15, 30, "terreo", cor, "torch" if cor == "#ff9a3c" else None)
    mapas_c3.luzes_extra(c, codigo, m.RAIZ)
    for slug, x, y in cfg["tokens"]:
        ator = m.ATORES[slug]
        proto = ator["prototypeToken"]
        lado = proto.get("width", 1)
        em = (min(max(x, 0), colunas - lado), min(max(y, 0), linhas - lado))
        c.token(proto.get("name") or ator["name"], proto["texture"]["src"], em, "terreo", ator["_id"],
                proto.get("disposition", -1), True, lado)
        c.doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
    c.nota(cfg["nome"], (1.5, 1.5), "terreo", doc_id("journal", journal_cod),
           doc_id("page", f"{journal_cod}|{cfg['pagina']}"))
    return c.doc


def pastas_de_atores(slugs: list[str]) -> list[dict]:
    conhecidas = {doc_id("folder", f"ator|ato{n}|{c}"): (n, c) for n in range(1, 8) for c in CATEGORIAS}
    docs = {}
    for ident in sorted({m.ATORES[s]["folder"] for s in slugs}, key=lambda i: conhecidas[i]):
        n, categoria = conhecidas[ident]
        raiz = pasta("Actor", "SKT", "Actor|SKT")
        nome, chave = ("Corte das Escamas", "Actor|Corte") if n == 7 else (f"Ato {n}", f"Actor|Ato {n}")
        ato = pasta("Actor", nome, chave, raiz["_id"])
        for doc in (raiz, ato, pasta("Actor", categoria, f"ator|ato{n}|{categoria}", ato["_id"])):
            docs[doc["_id"]] = doc
    return list(docs.values())


def pastas_comuns() -> tuple[list[dict], dict]:
    docs, ids = [], {}
    for tipo in ("JournalEntry", "Scene", "Macro"):
        raiz = pasta(tipo, "SKT", f"{tipo}|SKT")
        filho = pasta(tipo, "Corte das Escamas", f"{tipo}|Corte", raiz["_id"])
        docs += [raiz, filho]
        ids[tipo] = filho["_id"]
    return docs, ids


def com_arte(journal: dict, codigo: str, arte: dict) -> dict:
    """Insere uma página de imagem logo antes da página de texto indicada."""
    for slug, (titulo, caminho) in arte.items():
        pos = next(i for i, p in enumerate(journal["pages"]) if p["_id"] == doc_id("page", f"{codigo}|{slug}"))
        pagina = m.pagina_imagem(f"{codigo}|img-{slug}", titulo, f"{ASSETS}/{caminho}", 0)
        pagina["sort"] = journal["pages"][pos]["sort"] - 50000
        journal["pages"].insert(pos, pagina)
    return journal


def montar(textos: dict, nomes_cenas: dict) -> list[dict]:
    cfg = yaml.safe_load((m.RAIZ / "dados" / "dragoes.yaml").read_text(encoding="utf-8"))
    itens = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in COMUM_ITENS.glob("*.json")}
    m.ITENS.update(itens)
    for arco in cfg["arcos"].values():
        nomes_cenas.update({c: f"{c} · {d['nome']}" for c, d in arco["cenas"].items()})
    lig = m.Ligacoes(textos, nomes_cenas)

    prontas = []
    for ordem, (chave, arco) in enumerate(cfg["arcos"].items(), 1):
        pastas, ids = pastas_comuns()
        codigo = arco["journal"]
        # H-09 aparece no journal comum, por isso vai em todas
        cartas = {"H-09": "h-09-carta-purpura"} | arco["cartas"]
        cenas = [cena(c, d, codigo, ids["Scene"]) for c, d in arco["cenas"].items()]
        journals = [com_arte(m.montar_journal("J7.0", textos["J7.0"], lig, ids["JournalEntry"]), "J7.0",
                             cfg["comum"]["arte"]),
                    com_arte(m.montar_journal(codigo, textos[codigo], lig, ids["JournalEntry"]), codigo, arco["arte"])]
        for c, imagem in cartas.items():
            carta = m.montar_journal(c, textos[c], lig, ids["JournalEntry"])
            journals.append(m.com_imagem(carta, c, textos[c]["nome"], f"art/handouts/{imagem}.webp"))

        citados, tesouro = set(), set()
        for jor in ["J7.0", codigo]:
            for _slug, _titulo, texto in textos[jor]["paginas"]:
                citados.update(re.findall(r"\[\[ator:([^\]|]+)", texto))
                tesouro.update(re.findall(r"\[\[item:([^\]|]+)", texto))
        por_id = {a["_id"]: s for s, a in m.ATORES.items()}
        citados.update(por_id[t["actorId"]] for c in cenas for t in c["tokens"])
        atores = sorted(citados)
        docs_pastas = pastas + pastas_de_atores(atores)
        if tesouro:
            raiz = pasta("Item", "SKT", "Item|SKT")
            corte = pasta("Item", "Corte das Escamas", "Item|Corte", raiz["_id"])
            docs_pastas += [raiz, corte, pasta("Item", "Tesouro", "item|ato7|Tesouro", corte["_id"])]
        doc = aventura(f"corte-{chave}", arco["nome"],
                       "<p>Arco opcional da Corte das Escamas. Comece pelo journal J7.0. Os tokens entram escondidos.</p>",
                       700 + ordem * 10, folders=docs_pastas,
                       actors=[f"../_comum/atores/{s}.json" for s in atores],
                       items=[f"../_comum/itens-dragoes/{s}.json" for s in sorted(tesouro)],
                       journal=journals, scenes=cenas,
                       macros=[macro("M-05", "M-05 Retirada do dragão",
                                     (m.RAIZ / "scripts" / "macros" / "M-05.js").read_text(encoding="utf-8"),
                                     ids["Macro"])])
        capa = "art/capas/capa-corte-das-escamas.webp"
        if (m.MODULO / "assets" / capa).is_file():
            doc["img"] = f"{ASSETS}/{capa}"
        doc["caption"] = f"<p>Arco A{ordem}</p>"
        destino = m.FONTE / PACOTE / f"{chave}.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{doc['name']}: {len(cenas)} cenas, {len(journals)} journals, {len(atores)} atores, "
              f"{len(tesouro)} itens, {sum(len(c['tokens']) for c in cenas)} tokens")
        prontas.append(doc)
    return prontas
