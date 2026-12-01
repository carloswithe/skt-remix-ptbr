"""Aventuras dos Atos 4 (um covil por aventura), 5 e 6. Chamado por scripts/montar.py.

Entradas: dados/atos456.yaml, dados/texto/J4.md a J6.md e as tabelas de área do documento 01.
"""
import json
import re

import yaml

import andares
import mapas_c3
import montar as m
import piramide
import povoar
from documentos import ASSETS, MOD, Cena, aventura, macro
from ids import doc_id

CATEGORIAS = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
              "Elementais e construtos"]
JOURNALS_ATO5 = [f"J5.{i}" for i in range(1, 13)]
JOURNALS_ATO6 = [f"J6.{i}" for i in range(1, 8)]
CARTAS = {"H-03": "h-03-moeda", "H-04": "h-04-carta-zalto", "H-05": "h-05-carta-kayalithica"}
AMBIENTES = {"J4.6": {"visao": ("A pirâmide", "z-15-piramide-exterior"),
                      "lorde": ("A câmara do ritual", "z-16-camara-do-ritual")}}
SUBMERSAS = {"R-01": ("R-01 · Ascarle: praça submersa", "r-01-ascarle-praca"),
             "R-02": ("R-02 · Skullport: porto subterrâneo", "r-02-porto-subterraneo"),
             "R-03": ("R-03 · Salão do Luar Refletido", "r-03-salao-do-luar")}
PIRAMIDE = {"P-01": "P-01 · Pirâmide de Dorsnarg: térreo",
            "P-02": "P-02 · Pirâmide de Dorsnarg: câmara do ritual"}
PINO_REMIX = {"R-01": (20, 17), "R-02": (13, 7), "R-03": (15, 7)}
LADO_VISTA = 1600


# ---------------------------------------------------------------- páginas de área

def linhas_de_tabela(bloco: str) -> list[list[str]]:
    """Linhas da primeira tabela do bloco, sem o cabeçalho e a régua."""
    linhas = []
    for linha in bloco.splitlines():
        if linha.startswith("|"):
            linhas.append([c.strip() for c in linha.strip().strip("|").split("|")])
        elif linhas:
            break
    return linhas[2:]


def areas_do_doc(codigo: str, cfg: dict) -> list[tuple[str, list[int], str, str]]:
    """(slug, números cobertos, título, corpo) de cada página de área do journal."""
    if codigo in cfg["areas_livro"]:
        dados = cfg["areas_livro"][codigo]
        return [(f"a{n}", [n], f"{n}. {nome}", f"**Local:** {nome}. Livro p. {dados['pagina']}.")
                for n, nome in enumerate(dados["nomes"], 1)]
    texto = m.DOC01.read_text(encoding="utf-8")
    if codigo.startswith("J4."):
        bloco = texto[texto.index(f"#### {codigo} "):]
    elif codigo == "J5.2":
        bloco = texto[texto.index("**Turbilhão: áreas**"):]
    else:
        bloco = texto[texto.index("### Ato 6: A Nova Ordning"):]
        bloco = bloco[bloco.index("| Área | Local |") - 1:]
    bloco = bloco[bloco.index("\n|") + 1:]
    saida = []
    for celulas in linhas_de_tabela(bloco):
        rotulo = celulas[0]
        numeros = [int(n) for n in re.findall(r"\d+", rotulo)]
        if numeros:
            faixa = list(range(numeros[0], numeros[-1] + 1))
            slug = f"a{numeros[0]}"
        else:
            faixa, slug = [], rotulo.lower()
        if codigo == "J5.2":
            titulo, corpo = f"Áreas {rotulo}", f"**Locais:** {celulas[1]}."
        elif codigo == "J4.6":
            titulo = f"{rotulo}. {celulas[1]}"
            corpo = f"**No suplemento:** {celulas[2] or 'sem ameaça'}\n\n**Para 4 personagens:** {celulas[3] or 'igual'}"
        else:
            titulo = f"{rotulo}. {celulas[1]}" if numeros else rotulo
            corpo = f"**Local:** {celulas[1]}.\n\n**Ameaça ou interesse:** {celulas[2]}."
        saida.append((slug, faixa, m.sem_travessao(titulo), corpo))
    if not saida:
        raise ValueError(f"{codigo}: tabela de áreas não encontrada no documento 01")
    return saida


def completar_areas(textos: dict, cfg: dict) -> dict[str, dict[str, str]]:
    """Insere as páginas de área nos journals. Devolve rótulo de pino -> slug, por journal."""
    mapa_pinos = {}
    for codigo, fichas in cfg["areas"].items():
        novas, indice = [], {}
        for slug, faixa, titulo, corpo in areas_do_doc(codigo, cfg):
            chave = faixa[0] if faixa else slug
            nomes = fichas.get(chave, [])
            if nomes:
                corpo += "\n\n**Fichas:** " + ", ".join(f"[[ator:{s}]]" for s in nomes) + "."
            novas.append((slug, titulo, corpo))
            indice.update({str(n): slug for n in faixa})
            indice[slug] = slug
        paginas = textos[codigo]["paginas"]
        corte = next((i + 1 for i, p in enumerate(paginas) if p[0] == "defesas"), len(paginas))
        textos[codigo]["paginas"] = paginas[:corte] + novas + paginas[corte:]
        mapa_pinos[codigo] = indice
    return mapa_pinos


# ---------------------------------------------------------------- cenas

def conversor(mapa: dict):
    """Da vista (lado maior 1600 px) para quadrados da cena cortada."""
    medida = mapa["medida"]
    q = medida["quadrado_foundry_origem"]
    dx, dy = next(iter(medida["deslocamentos"].values()))
    cena = mapa["cena"]
    largura_original = cena["quadrados"][0] * q + dx % q
    return lambda x, y, original: ((x * original / LADO_VISTA - dx % q) / q, (y * original / LADO_VISTA - dy % q) / q)


def cena(codigo: str, cfg: dict, mapas: dict, originais: dict, journal_cod: str, indice: dict, textos: dict,
         pasta_id: str) -> dict:
    info = mapas[codigo]["cena"]
    pes = mapas[codigo]["pes_impresso"] / mapas[codigo]["subdivisao"]
    primeiro = f"{ASSETS}/{info['niveis'][0]['arquivo']}"
    luzes = yaml.safe_load((m.RAIZ / "dados" / "luzes_oficiais.yaml").read_text(encoding="utf-8"))
    luz = luzes["cenas"].get(codigo)
    escuridao, global_ = luzes["perfis"][luz["perfil"] if luz else "D"]
    c = Cena(codigo, cfg["nome"], info["largura"], info["altura"], info["quadrado"], round(pes), escuridao, global_,
             m.miniatura(codigo, primeiro))
    c.doc["folder"] = pasta_id
    nivel = info["niveis"][0]
    c.nivel(nivel["slug"], nivel["nome"], primeiro, *nivel["elevacao"])
    arquivo = m.RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    if arquivo.is_file():
        for p in yaml.safe_load(arquivo.read_text(encoding="utf-8"))["niveis"]["terreo"]["paredes"] or []:
            for de, para in zip(p["caminho"], p["caminho"][1:]):
                if de != para:
                    c.parede(p["tipo"], de, para, nivel["slug"])
    if luz:
        por_quadrado = luzes["vista"] / max(info["quadrados"])
        for tipo, pontos in luz["pontos"].items():
            claro, penumbra, cor, animacao = luzes["tipos"][tipo]
            for x, y in pontos:
                c.luz((x / por_quadrado, y / por_quadrado), claro, penumbra, nivel["slug"], cor, animacao)
    converter = conversor(mapas[codigo])
    original = originais[codigo]
    maximo_x, maximo_y = info["quadrados"]

    def ponto(x, y, folga=0.0):
        px, py = converter(x, y, original)
        return (min(max(px, 0), maximo_x - folga), min(max(py, 0), maximo_y - folga))

    for rotulo, (x, y) in cfg.get("pinos", {}).items():
        chave = re.match(r"\d+", rotulo)
        slug = indice[chave.group(0) if chave else rotulo]
        texto = "Krigvind" if rotulo == "krigvind" else f"Área {rotulo}"
        c.nota(texto, ponto(x, y), nivel["slug"], doc_id("journal", journal_cod),
               doc_id("page", f"{journal_cod}|{slug}"))

    def largura(slug_ator):
        """Lado do token em quadrados da cena: o prototipo conta quadrados de 5 pés."""
        quadrados = m.ATORES[slug_ator]["prototypeToken"].get("width", 1) * 5 / round(pes)
        return max(0.5, round(quadrados * 2) / 2)

    def token(slug_ator, centro, versao=None, desvio=0.0):
        ator = m.ATORES[slug_ator]
        proto = ator["prototypeToken"]
        lado = largura(slug_ator)
        em = (centro[0] - lado / 2 + desvio, centro[1] - lado / 2)
        em = tuple(min(max(round(v * 2) / 2, 0), maximo - lado) for v, maximo in zip(em, (maximo_x, maximo_y)))
        c.token(proto.get("name") or ator["name"], proto["texture"]["src"], em, nivel["slug"], ator["_id"],
                proto.get("disposition", -1), True, lado)
        c.doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
        if versao:
            c.doc["tokens"][-1]["flags"] = {MOD: {"versao": versao}}

    for slug_ator, x, y in cfg.get("tokens", []):
        token(slug_ator, ponto(x, y))
    lorde = cfg.get("lorde")
    if lorde:
        centro = ponto(*lorde["em"])
        for versao in ("n8", "n10", "n12"):
            # o lorde no centro; os tenentes alternam à direita e à esquerda
            direita = esquerda = largura(lorde[versao][0])
            for i, slug_ator in enumerate(lorde[versao]):
                desvio = 0.0
                if i % 2 == 1:
                    desvio, direita = direita, direita + largura(slug_ator)
                elif i:
                    desvio, esquerda = -esquerda, esquerda + largura(slug_ator)
                token(slug_ator, centro, versao, desvio)
    andares.aplicar(c, codigo)
    povoar.aplicar(c, codigo, m.ATORES)
    return c.doc


def cena_remix(codigo: str, journal_cod: str, slug: str, pasta_id: str) -> dict:
    """Mapa gerado, grade de 5 pés com 100 px por quadrado. Paredes de dados/paredes_c3.txt, luzes de luzes_remix."""
    nome, arquivo = SUBMERSAS[codigo]
    src = f"{ASSETS}/maps/remix/{arquivo}.webp"
    with m.Image.open(m.MODULO / "assets" / "maps" / "remix" / f"{arquivo}.webp") as im:
        largura, altura = im.size
    luzes = yaml.safe_load((m.RAIZ / "dados" / "luzes_remix.yaml").read_text(encoding="utf-8"))
    tipos, cfg = luzes["tipos"], luzes[codigo]
    escuridao, global_ = mapas_c3.LUZ[cfg["luz"]]
    c = Cena(codigo, nome, largura, altura, 100, 5, escuridao, global_, m.miniatura(codigo, src))
    c.doc["folder"] = pasta_id
    c.nivel("terreo", "Térreo", src, 0, 20)
    for x, y, tipo in cfg["pontos"]:
        claro, penumbra, cor, animacao = tipos[tipo]
        c.luz((x / cfg["px"], y / cfg["px"]), claro, penumbra, "terreo", cor, animacao)
    arquivo_paredes = m.RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    for p in yaml.safe_load(arquivo_paredes.read_text(encoding="utf-8"))["niveis"]["terreo"]["paredes"]:
        for de, para in zip(p["caminho"], p["caminho"][1:]):
            if de != para:
                c.parede(p["tipo"], de, para, "terreo")
    c.nota(nome.split(" · ")[1], tuple(PINO_REMIX[codigo]), "terreo", doc_id("journal", journal_cod),
           doc_id("page", f"{journal_cod}|{slug}"))
    povoar.aplicar(c, codigo, m.ATORES)
    return c.doc


def cena_piramide(codigo: str, nome: str, indice: dict, pasta_id: str) -> dict:
    """Mapa redesenhado por scripts/piramide.py: paredes, pinos e tokens saem de dados/piramide.yaml."""
    cfg = yaml.safe_load((m.RAIZ / "dados" / "piramide.yaml").read_text(encoding="utf-8"))[codigo]
    q, lado = cfg["px"], cfg["quadrados"] * cfg["px"]
    src = f"{ASSETS}/maps/piramide/{piramide.ARQUIVOS[codigo]}"
    c = Cena(codigo, nome, lado, lado, q, 5, 0, True, m.miniatura(codigo, src))
    c.doc["folder"] = pasta_id
    c.nivel("terreo", "Térreo", src, 0, 20)
    arquivo = m.RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    for p in yaml.safe_load(arquivo.read_text(encoding="utf-8"))["niveis"]["terreo"]["paredes"]:
        c.parede(p["tipo"], *p["caminho"], "terreo")

    def ponto(x, y):
        return tuple(v / q for v in piramide.ponto(cfg, x, y))

    for area, (x, y) in cfg["pinos"].items():
        area = str(area)
        slug = indice[re.match(r"\d+", area).group(0)]
        c.nota(f"Área {area}", ponto(x, y), "terreo", doc_id("journal", "J4.6"), doc_id("page", f"J4.6|{slug}"))

    def token(slug_ator, x, y, apelido=None, imagem=None, versao=None):
        ator = m.ATORES[slug_ator]
        proto = ator["prototypeToken"]
        tamanho = proto.get("width", 1)
        em = tuple(round(v - tamanho / 2) for v in ponto(x, y))
        src_token = f"{ASSETS}/tokens/{imagem}.webp" if imagem else proto["texture"]["src"]
        c.token(apelido or proto.get("name") or ator["name"], src_token, em, "terreo", ator["_id"],
                proto.get("disposition", -1), True, tamanho)
        c.doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
        if versao:
            c.doc["tokens"][-1]["flags"] = {MOD: {"versao": versao}}

    for dados in cfg["tokens"]:
        token(*dados)
    for versao, grupo in cfg.get("lorde", {}).items():
        for slug_ator, x, y in grupo:
            token(slug_ator, x, y, versao=versao)
    return c.doc


# ---------------------------------------------------------------- aventuras

def pastas_de_atores(slugs: list[str]) -> list[dict]:
    """Pastas SKT / Ato N / categoria de todos os atores, inclusive os de atos anteriores."""
    conhecidas = {doc_id("folder", f"ator|ato{n}|{c}"): (n, c) for n in range(1, 7) for c in CATEGORIAS}
    usadas = {m.ATORES[s]["folder"] for s in slugs}
    docs = {}
    for ident in sorted(usadas, key=lambda i: conhecidas[i]):
        n, categoria = conhecidas[ident]
        raiz = m.pasta("Actor", "SKT", "Actor|SKT")
        ato = m.pasta("Actor", f"Ato {n}", f"Actor|Ato {n}", raiz["_id"])
        folha = m.pasta("Actor", categoria, f"ator|ato{n}|{categoria}", ato["_id"])
        for doc in (raiz, ato, folha):
            docs[doc["_id"]] = doc
    return list(docs.values())


def atores_citados(textos: dict, journals: list[str], cenas: list[dict]) -> list[str]:
    citados = set()
    for codigo in journals:
        for _slug, _titulo, texto in textos[codigo]["paginas"]:
            citados.update(re.findall(r"\[\[ator:([^\]|]+)", texto))
    por_id = {a["_id"]: s for s, a in m.ATORES.items()}
    for c in cenas:
        citados.update(por_id[t["actorId"]] for t in c["tokens"])
    return sorted(citados)


def tabelas_do_covil(journals: list[str], codigos: list[str], pasta_id: str) -> list[dict]:
    """T-07 (sarcófagos) onde pedida e as T-06 dos journals da aventura."""
    covis = yaml.safe_load((m.RAIZ / "dados" / "tabelas_covis.yaml").read_text(encoding="utf-8"))
    saida = [tabela_sarcofagos(pasta_id)] if "T-07" in codigos else []
    for chave, d in covis.items():
        if d["journal"] in journals:
            saida.append(m.tabela_faixas(chave, d["nome"], d["dado"], d["resultados"], pasta_id))
    return saida


def atores_de_tabela(tabela: dict) -> list[str]:
    por_id = {a["_id"]: s for s, a in m.ATORES.items()}
    return [por_id[i] for r in tabela["results"] for i in re.findall(r"@UUID\[Actor\.(\w+)\]", r["description"])]


def tabela_sarcofagos(pasta_id: str) -> dict:
    tipos = ["ácido", "frio", "fogo", "força", "relâmpago", "necrótico", "radiante", "trovão"]
    faixas = [[i, i, f"Explosão de {t}. Raio: 1d6 x 3 m. Destreza CD 15, 4d10, metade em sucesso.", None]
              for i, t in enumerate(tipos, 1)]
    return m.tabela_faixas("T-07", "T-07 · Armadilha dos sarcófagos", 8, faixas, pasta_id)


def montar(textos: dict, nomes_cenas: dict) -> list[dict]:
    cfg = yaml.safe_load((m.RAIZ / "dados" / "atos456.yaml").read_text(encoding="utf-8"))
    mapas = yaml.safe_load((m.RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))
    originais = {x["codigo"]: max(x["pixels_previstos"]) for x in m.ler_tabela_mapas()}
    indices = completar_areas(textos, cfg)
    nomes_cenas.update({c: v["nome"] for c, v in cfg["cenas"].items()})
    nomes_cenas.update({c: nome for c, (nome, _) in SUBMERSAS.items()})
    nomes_cenas.update(PIRAMIDE)
    lig = m.Ligacoes(textos, nomes_cenas)

    ajuste = macro("M-04", "M-04 Versão do lorde",
                   (m.RAIZ / "scripts" / "macros" / "M-04.js").read_text(encoding="utf-8"), None)

    planos = [(chave, d["ato"], d["nome"], d["ordem"], [d["journal"]], d.get("handouts", []), d.get("tabelas", []),
               "<p>Covil de um lorde gigante. Tokens escondidos; use a macro M-04 para escolher a versão.</p>",
               "<p>Níveis 8 a 12</p>", "skt-ato4", chave) for chave, d in cfg["aventuras"].items()]
    planos.append(("ato5", 5, "SKT 5: O Rei Desaparecido", 500, JOURNALS_ATO5, ["H-03"], [],
                   "<p>Níveis 9 a 10. Turbilhão, a Grande Dama e o Morkoth.</p>", "<p>Níveis 9 a 10</p>",
                   "skt-ato5", "skt-ato5"))
    planos.append(("ato6", 6, "SKT 6: A Nova Ordning", 600, JOURNALS_ATO6, [], [],
                   "<p>Níveis 10 a 12. A caçada a Iymrith, a guerra e os epílogos.</p>", "<p>Níveis 10 a 12</p>",
                   "skt-ato6", "skt-ato6"))

    prontas = []
    for chave, ato, nome, ordem, journals, handouts, tabelas, descricao, legenda, pacote, arquivo in planos:
        tipos = {"JournalEntry": [], "Scene": []}
        tem_tabela = bool(tabelas_do_covil(journals, tabelas, ""))
        if tem_tabela:
            tipos["RollTable"] = []
        if ato == 4:
            tipos["Macro"] = []
        pastas, ids = m.pastas(f"Ato {ato}", tipos)
        cenas = []
        for codigo, c in cfg["cenas"].items():
            if c["aventura"] != chave:
                continue
            journal_cod = c.get("journal") or ("J5.2" if ato == 5 else journals[0])
            cenas.append(cena(codigo, c, mapas, originais, journal_cod, indices[journal_cod], textos, ids["Scene"]))
        if chave == "dorsnarg":
            cenas += [cena_piramide(c, n, indices["J4.6"], ids["Scene"]) for c, n in PIRAMIDE.items()]
        if chave == "ato5":
            cenas += [cena_remix(c, "J5.8", "ascarle", ids["Scene"]) for c in SUBMERSAS]
        docs_journal = [m.montar_journal(c, textos[c], lig, ids["JournalEntry"]) for c in journals]
        for c in handouts:
            doc_carta = m.montar_journal(c, textos[c], lig, ids["JournalEntry"])
            docs_journal.append(m.com_imagem(doc_carta, c, textos[c]["nome"], f"art/handouts/{CARTAS[c]}.webp"))
        for codigo, paginas in AMBIENTES.items():
            if codigo in journals:
                alvo = docs_journal[journals.index(codigo)]
                for slug, (titulo, arte) in paginas.items():
                    pos = next(i for i, p in enumerate(alvo["pages"]) if p["_id"] == doc_id("page", f"{codigo}|{slug}"))
                    ordem = alvo["pages"][pos]["sort"] // 100000
                    imagem = m.pagina_imagem(f"{codigo}|img-{slug}", titulo,
                                             f"{ASSETS}/art/locais/{arte}.webp", ordem)
                    imagem["sort"] -= 50000
                    alvo["pages"].insert(pos, imagem)
        do_covil = tabelas_do_covil(journals, tabelas, ids.get("RollTable", ""))
        atores = sorted(set(atores_citados(textos, journals, cenas)) | {s for t in do_covil for s in atores_de_tabela(t)})
        colecoes = dict(folders=pastas + pastas_de_atores(atores),
                        actors=[f"../_comum/atores/{s}.json" for s in atores],
                        journal=docs_journal, scenes=cenas)
        if tem_tabela:
            colecoes["tables"] = do_covil
        if ato == 4:
            colecoes["macros"] = [ajuste | {"folder": ids["Macro"]}]
        colecoes = m.com_itens(colecoes, textos, journals)
        doc = aventura(chave if ato == 4 else f"ato{ato}", nome, descricao, ordem, **colecoes)
        capa = f"art/capas/capa-ato{ato}.webp"
        if (m.MODULO / "assets" / capa).is_file():
            doc["img"] = f"{ASSETS}/{capa}"
        doc["caption"] = legenda
        destino = m.FONTE / pacote / f"{arquivo}.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{nome}: {len(cenas)} cenas, {len(docs_journal)} journals, {len(atores)} atores")
        prontas.append(doc)
    return prontas
