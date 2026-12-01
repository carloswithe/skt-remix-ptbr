# Projeto: módulo Foundry skt-remix-ptbr (uso privado)

## Fontes de verdade
- entrada/docs/01-estrutura-modulo.md: o que existe, códigos e conteúdo
- entrada/docs/02-prompts-imagens.md: nomes, grades e tamanhos das imagens
- entrada/docs/03-instrucoes-foundry.md: como montar
- dados/formatos.md: formato dos documentos no v14. Os documentos são gerados por scripts/documentos.py,
  como no sombraneon-foundry. Não há arquivo modelo exportado do Foundry.
Leia só os trechos da etapa atual, mas leia por inteiro.

## Versões
Foundry 14.371, dnd5e 6.1.2 com regras de 2014, foundryvtt-cli 3.0.5.

## Regras de texto
- Português do Brasil, nomes próprios em inglês (tradução entre parênteses na primeira menção).
- Nunca usar travessões em texto gerado. Use vírgula, dois pontos ou ponto.
- Escrever com palavras próprias. Não copiar trechos do livro nem do suplemento.
- Não usar 5e.tools nem outras cópias não autorizadas.
- Dúvida de nome, número ou regra: marcar (conferir) e listar no relatório. Não inventar.

## Regras técnicas
- Todo _id vem de scripts/ids.py. Nunca escrever id à mão.
- Todas as cenas com padding 0.
- Campo novo ou incerto: conferir no dnd5e-fonte ou no foundry-vtt-types (branch 14_371) e anotar em dados/formatos.md.
- Nunca alterar entrada/. Nunca apagar arquivos sem me pedir.
- Antes de compilar: scripts/validar.py sem erros.
- Compilar e copiar para o Foundry somente com o Foundry fechado.

## Conferência (não parar para pedir aprovação)
Decisão de 2026-11-30: seguir direto e validar depois de feito. Continuar gerando as prévias
(grade, paredes, tabela de fichas) em previa/ e apontar no relatório onde conferir.

## Imagens dos nomeados
- entrada/docs/04-pacote-nomeados.md: prompts e nomes das 94 imagens novas.
- entrada/docs/05-instrucoes-substituicao.md: como trocar.
- Ordem: importar_zips, importar_arte, recortar_tokens --aplicar, substituir_nomeados --aplicar --aro "#8A8062", montar, validar, compilar.
- Opção escolhida (2026-12-01): token com aro fino, --aro "#8A8062".
- importar_zips.py devolve os tokens oficiais: depois dele, rodar substituir_nomeados.py --aplicar --aro "#8A8062".
- Depois de importar_arte.py, rodar recortar_tokens.py --aplicar: os tokens do documento 02 voltam quadrados (05, seção 8).
- Nunca criar imagem provisória para códigos N.
- Nunca alterar nem apagar backup/tokens-oficiais/.

## Fim de cada etapa
Relatório curto: o que foi criado, o que falta, itens (conferir), imagens ausentes.
Commit local no git com o nome da etapa.
