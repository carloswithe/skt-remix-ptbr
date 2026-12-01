# Storm King's Thunder: Remix PT-BR

Módulo de mesa para Foundry VTT: a aventura oficial *Storm King's Thunder* reorganizada com a estrutura do *Alexandrian Remix*, a pirâmide dos gigantes do deserto, seis arcos de dragão e cem mapas para a Fronteira Selvagem, tudo em português do Brasil.

> **Uso privado.** O pacote contém mapas e tokens oficiais. Não torne este repositório público, não adicione colaboradores e não compartilhe o zip.

| Item | Valor |
|---|---|
| ID do módulo | `skt-remix-ptbr` |
| Foundry VTT | v14 (referência 14.371) |
| Sistema | D&D Fifth Edition (`dnd5e`) 6.1.2, com **Rules Version** em **Legacy** (regras de 2014) |
| Mesa | 4 jogadores, níveis 1 a 12 (pode começar no 5) |
| Estado atual | Atos 0 a 3 prontos, Atos 4 a 6 com paredes e portas e pirâmide redesenhada, aguardando teste na mesa |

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

| Compêndio | Conteúdo previsto | Situação |
|---|---|---|
| `skt-ato0` | Sessão zero e Guia do Mestre: drive da história, relógios, pistas, facções | 10 journals, 2 cenas, 2 macros, 14 playlists vazias |
| `skt-ato1` | A Grande Agitação: Nightstone, Dripping Caves, torre de Zephyros | 3 cenas, 36 atores, 5 itens, 9 journals |
| `skt-ato2` | Rumores: Bryn Shander, Goldenfields, Triboar | 3 mapas de cidade, 46 atores, 8 journals |
| `skt-ato3` | Fronteira Selvagem: atlas do Norte, Eye of the All-Father, dirigível | 15 cenas, atlas com 164 pinos, 13 tabelas, 49 atores |
| `skt-ato4` | Lordes Gigantes: um documento por covil | 6 covis: 14 cenas com pinos de área, lordes em 3 versões, macro M-04 |
| `skt-ato5` | O Rei Desaparecido: Maelstrom e a teia do Kraken | 8 cenas, 26 atores, 13 journals |
| `skt-ato6` | A Nova Ordning: covil de Iymrith e desfechos | 2 cenas, 6 atores, 7 journals |
| `skt-dragoes` | A Corte das Escamas: um documento por dragão | 6 arcos: 18 cenas, 47 atores, 8 itens |
| `skt-mapas-fronteira` | 100 mapas do Capítulo 3, em pastas por região | 100 cenas em 7 regiões, 87 com paredes e portas |

O que já vem no pacote: os 40 mapas oficiais (versão dos jogadores), 9 versões do Mestre e 196 tokens.

**Como usar:** importe primeiro o `skt-ato0`, depois o `skt-ato1` (abra o compêndio, abra a aventura e use **Import**). Comece pelo journal `J1.1`. Os tokens das cenas entram escondidos. Em Nightstone, o interior das construções é jogado nas plantas à direita do mapa. Nos covis, a macro **Versão do lorde** (M-04) revela os tokens `n8`, `n10` ou `n12`. Na pirâmide, `P-01` é o térreo e `P-02` a câmara do ritual: a passagem entre elas é a porta secreta ao lado do sarcófago 18, e a troca de cena é manual. As cenas dos Atos 4 a 6 têm paredes, portas e luzes. As cenas de noite, interior e escuridão (perfis N, I e E do documento 01, inclusive nos mapas do Capítulo 3 e dos dragões) não têm luz global: fora do alcance das fontes, quem não tem visão no escuro precisa de luz própria. Para clarear uma cena, ligue a luz global na configuração dela. Reimportar substitui os documentos de mesmo ID no mundo, então faça backup antes.

## Roteiro

- [x] 1. Fundação: estrutura, scripts, importação dos zips
- [x] 2. Atos 0 e 1
- [x] 3. Ato 2
- [x] 4. Ato 3, base
- [x] 5. Mapas do Capítulo 3: cenas, paredes e links, aguardando teste
- [ ] 6. Ato 4: base, paredes e pirâmide prontas; faltam andares
- [ ] 7. Atos 5 e 6: base e paredes prontas, incluindo R-01 a R-03; faltam andares
- [x] 8. Arcos de dragão, aguardando teste

Os documentos são gerados por código (`scripts/documentos.py`), sem arquivo modelo exportado do Foundry. O formato do v14 foi testado e aprovado no The Forge (v0.1.2). Os campos estão em `dados/formatos.md`.

## Imagens

As 217 imagens do documento 02 foram geradas no Magnific e importadas: capas, cartas, retratos, tokens e mapas. Os 100 mapas do Capítulo 3 têm cenas no compêndio `skt-mapas-fronteira` e os 18 mapas dos dragões, no `skt-dragoes`.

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
    ├── atores.py                fichas e itens do ato a partir do SRD
    ├── atores_ato2.py           os 18 PdMs especiais e os monstros do Ato 2
    ├── atores_ato3.py           PdMs e monstros do Ato 3
    ├── paredes.py               coordenadas numeradas e prévia de paredes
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

Ficam fora do git: `entrada/` (documentos, livro, suplemento, zips e arte), `previa/`, `entrega/` e os arquivos gerados do módulo.

## Desenvolvimento

Requisitos: Node 22 ou mais novo, Python 3.11 ou mais novo e a pasta `entrada/` preenchida.

```
npm install
pip install -r requirements.txt
python scripts/importar_zips.py
python scripts/importar_arte.py
python scripts/grade.py aplicar S1-01 S1-02 S1-03   # e os demais códigos de dados/mapas.yaml
python scripts/atores.py
python scripts/atores_ato2.py
python scripts/atores_ato3.py
python scripts/atores_ato456.py
python scripts/atores_dragoes.py
python scripts/paredes_auto.py
python scripts/paredes_c3.py gerar
python scripts/piramide.py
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
