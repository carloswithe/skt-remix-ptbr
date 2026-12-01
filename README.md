# Storm King's Thunder: Remix PT-BR

Módulo de mesa para Foundry VTT: a aventura oficial *Storm King's Thunder* reorganizada com a estrutura do *Alexandrian Remix*, a pirâmide dos gigantes do deserto, seis arcos de dragão e cem mapas para a Fronteira Selvagem, tudo em português do Brasil.

> **Uso privado.** O pacote contém mapas e tokens oficiais. Não torne este repositório público, não adicione colaboradores e não compartilhe o zip.

| Item | Valor |
|---|---|
| ID do módulo | `skt-remix-ptbr` |
| Foundry VTT | v14 (referência 14.371) |
| Sistema | D&D Fifth Edition (`dnd5e`) 6.1.2, com **Rules Version** em **Legacy** (regras de 2014) |
| Mesa | 4 jogadores, níveis 1 a 12 (pode começar no 5) |
| Estado atual | Completo conforme os documentos de projeto, aguardando teste na mesa |

## Instalação

No Foundry, em **Módulos de complemento > Instalar módulo**, cole no campo *URL do manifesto*:

```
https://github.com/carloswithe/skt-remix-ptbr/releases/latest/download/module.json
```

O repositório é privado: sem um acesso autenticado ao GitHub, a URL responde *404*. O manifesto aponta o download para o `module.zip` da mesma release, então o método de acesso precisa valer para os dois arquivos.

**Alternativa manual (The Forge):** baixe o `module.zip` na [página de releases](https://github.com/carloswithe/skt-remix-ptbr/releases) e envie em **My Foundry > Summon Import Wizard**.

Depois, no mundo, ative o módulo em **Manage Modules**.

## Compêndios

Todos ficam na pasta **Storm King's Thunder** e só o Mestre os vê.

| Compêndio | Conteúdo |
|---|---|
| `skt-ato0` | Sessão zero e Guia do Mestre (drive, relógios, pistas, facções, protagonistas): 11 journals, 2 cenas, 2 macros, 14 playlists vazias, tabela T-04 |
| `skt-ato1` | A Grande Agitação: 3 cenas, 41 atores, 5 itens, 9 journals |
| `skt-ato2` | Rumores: 3 mapas de cidade, 46 atores, 2 itens, 8 journals |
| `skt-ato3` | Fronteira Selvagem: 15 cenas, atlas com 164 pinos, 70 atores, 14 tabelas, 16 journals |
| `skt-ato4` | Lordes Gigantes, um documento por covil: 14 cenas, lordes em 3 versões, 18 itens, tabelas T-06 e T-07 |
| `skt-ato5` | O Rei Desaparecido: 8 cenas, 51 atores, 13 journals |
| `skt-ato6` | A Nova Ordning: 2 cenas, 6 atores, 7 journals |
| `skt-dragoes` | A Corte das Escamas, um documento por dragão: 18 cenas, 47 atores, 8 itens, macro M-05 |
| `skt-mapas-fronteira` | 100 mapas do Capítulo 3 em 7 regiões, com paredes e luzes |

O pacote traz ainda os 40 mapas oficiais (versão dos jogadores), 9 versões do Mestre e 196 tokens.

## Como usar

1. Importe primeiro o `skt-ato0`, depois o `skt-ato1` (abra o compêndio, abra a aventura e use **Import**). Comece pelo journal `J1.1`.
2. Reimportar substitui os documentos de mesmo ID no mundo, então faça backup antes.
3. Os tokens das cenas entram escondidos.

**Andares.** `S1-01`, `S1-03`, `S3-13`, `S4-05`, `S4-12`, `S5-04` e `S5-05` têm níveis, com regiões de escada. Em Nightstone, os térreos ficam nas plantas à direita do mapa e os andares de cima no segundo nível.

**Luz.** As cenas de noite, interior e escuridão não têm luz global: fora do alcance das fontes, quem não tem visão no escuro precisa de luz própria. Para clarear uma cena, ligue a luz global na configuração dela.

**Macros.**

| Macro | Uso |
|---|---|
| M-01 | Painel de relógios |
| M-02 | Trecho de viagem (T-01 e T-03) |
| M-03 | Marca uma pista como entregue |
| M-04 | Revela os tokens do lorde na versão `n8`, `n10` ou `n12` |
| M-05 | Com o token do dragão selecionado, avisa a hora da retirada (um quarto dos PV ou terceira rodada) |

**Pirâmide.** `P-01` é o térreo e `P-02` a câmara do ritual: a passagem é a porta secreta ao lado do sarcófago 18, e a troca de cena é manual.

**Ajustes seus em paredes e luzes.** Corrija a cena no Foundry, use **Export Data**, salve em `entrada/modelo/ajustes/<codigo>.json` e rode `python scripts/paredes.py reimportar <codigo>`. As próximas montagens mantêm o seu ajuste.

## Estado

Tudo o que os documentos 01 e 03 pedem foi gerado e passa na validação estrutural. **Nada foi jogado nem testado no Foundry desde a v0.2.0**: trate a primeira abertura de cada ato como teste. O que foi escolha do módulo ou ficou em dúvida está marcado com `(conferir)`.

Os documentos são gerados por código (`scripts/documentos.py`), sem arquivo modelo exportado do Foundry. O formato do v14 foi testado e aprovado no The Forge (v0.1.2). Os campos estão em `dados/formatos.md`.

## Imagens

As 217 imagens do documento 02 foram geradas no Magnific e importadas: capas, cartas, retratos, tokens e mapas. Os 100 mapas do Capítulo 3 têm cenas no compêndio `skt-mapas-fronteira` e os 18 mapas dos dragões, no `skt-dragoes`.

**Personagens nomeados.** Os 47 nomeados têm arte própria (documento 04): o retrato é a imagem de ficha e o token novo foi gravado sobre o arquivo do token oficial, então atores e cenas continuam apontando para o mesmo caminho. Os retratos dos protagonistas `N01` a `N12` aparecem também no journal `J0.G5`. A Iymrith disfarçada mantém o token de gigante da tempestade. A lista está em `dados/nomeados.yaml`; os tokens oficiais ficam guardados em `backup/tokens-oficiais/` (fora do git) e `python scripts/substituir_nomeados.py --reverter --aplicar` os devolve.

Os 34 tokens do documento 02 também são redondos, com o mesmo aro (`scripts/recortar_tokens.py`).

## Estrutura do repositório

```
skt-remix-ptbr/
├── CLAUDE.md                    regras do projeto
├── dados/                       tokens, grades, paredes, fichas e textos
├── fonte/                       um JSON por documento (origem dos compêndios)
│   └── _comum/                  atores, itens e tabelas usados em vários atos
├── modulo/skt-remix-ptbr/       module.json (assets e packs são gerados)
└── scripts/
    ├── ids.py                   IDs fixos de 16 caracteres
    ├── documentos.py            construtores de cena, journal, tabela, macro e aventura
    ├── srd.py                   copia monstros do SRD
    ├── teste_formato.py         aventura temporária de teste
    ├── importar_zips.py         mapas e tokens dos zips para o módulo
    ├── substituir_nomeados.py   grava a arte nova sobre os tokens oficiais dos nomeados
    ├── retratos.py              retrato novo como imagem de ficha
    ├── recortar_tokens.py       recorte redondo dos tokens do documento 02
    ├── atores.py                fichas e itens do ato a partir do SRD
    ├── atores_ato2.py           os 18 PdMs especiais e os monstros do Ato 2
    ├── atores_ato3.py           PdMs e monstros do Ato 3
    ├── paredes.py               coordenadas, prévia e reimportação dos seus ajustes
    ├── ajustes.py               aplica os ajustes reimportados
    ├── andares.py               níveis e escadas dos mapas compostos
    ├── povoar.py                tokens em volta dos pinos de área
    ├── paredes_montes.py        paredes dos montes espirituais
    ├── atores_pdms.py           PdMs nomeados e criaturas de apoio
    ├── itens.py                 itens do apêndice B e do suplemento
    ├── atores_ato456.py         lordes em 3 versões, aliados e PdMs dos Atos 4 a 6
    ├── montar.py                junta textos, paredes, tokens e imagens em fonte/
    ├── atos456.py               aventuras, cenas e pinos dos Atos 4 a 6
    ├── piramide.py              desenha os dois mapas da pirâmide e suas paredes
    ├── mapas_c3.py              cenas dos 100 mapas do Capítulo 3
    ├── atores_dragoes.py        atores e itens dos arcos de dragão
    ├── atos_dragoes.py          as seis aventuras dos arcos
    ├── paredes_c3.py            paredes desses mapas (dados/paredes_c3.txt)
    ├── importar_arte.py         arte gerada para o módulo
    ├── grade.py                 mede a grade, gera prévias e corta os mapas oficiais
    ├── validar.py               conferências antes de compilar
    ├── compilar.mjs             gera os compêndios (LevelDB)
    └── empacotar.py             gera module.zip e module.json da release
```

Ficam fora do git: `entrada/` (documentos, livro, suplemento, zips e arte), `previa/`, `entrega/`, `backup/` e os arquivos gerados do módulo.

## Desenvolvimento

Requisitos: Node 22 ou mais novo, Python 3.11 ou mais novo e a pasta `entrada/` preenchida.

```
npm install
pip install -r requirements.txt
python scripts/importar_zips.py
python scripts/importar_arte.py
python scripts/recortar_tokens.py --aplicar
python scripts/substituir_nomeados.py --aplicar --aro "#8A8062"
python scripts/grade.py aplicar S1-01 S1-02 S1-03   # e os demais códigos de dados/mapas.yaml
python scripts/atores.py
python scripts/atores_ato2.py
python scripts/atores_ato3.py
python scripts/atores_ato456.py
python scripts/atores_dragoes.py
python scripts/atores_pdms.py
python scripts/itens.py
python scripts/paredes_auto.py
python scripts/paredes_c3.py gerar
python scripts/piramide.py
python scripts/paredes_montes.py
python scripts/montar.py
python scripts/validar.py
node scripts/compilar.mjs
python scripts/empacotar.py
```

Rode sempre da raiz do projeto. A compilação apaga do pacote o que não está em `fonte/`, então nunca edite o compêndio direto.

## Publicando uma nova versão

1. Em `modulo/skt-remix-ptbr/module.json`, suba `version` e a versão dentro de `download`.
2. Rode a validação, a compilação e o empacotamento.
3. Faça o commit e o push.
4. Crie a release com os dois arquivos:

```
gh release create vX.Y.Z entrega/module.json entrega/module.zip
```

## Créditos e licença

*Storm King's Thunder* e *Dungeons & Dragons* são da Wizards of the Coast. *The Desert Giant's Plan* é de James Introcaso. A estrutura de pistas se inspira em *The Alexandrian Remix*, de Justin Alexander. Este projeto não é oficial, não tem licença de distribuição e existe só para a mesa do autor.
