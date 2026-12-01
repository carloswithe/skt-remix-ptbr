// M-05 Retirada do dragão: selecione o token do ancião e rode. Avisa o Mestre quando ele perder um quarto
// dos pontos de vida ou quando a terceira rodada acabar. Rodar de novo com o mesmo token desliga o aviso.
const alvo = canvas.tokens.controlled[0];
if (!alvo?.actor) return ui.notifications.warn("Selecione o token do dragão antes de rodar a macro.");
game.sktRetirada ??= {};
const documento = alvo.document;
const chave = documento.uuid;
if (game.sktRetirada[chave]) {
  for (const [nome, id] of game.sktRetirada[chave].ganchos) Hooks.off(nome, id);
  delete game.sktRetirada[chave];
  return ui.notifications.info(`Aviso de retirada desligado para ${alvo.name}.`);
}
const estado = { ganchos: [], avisouPv: false, avisouRodada: false };
const avisar = motivo => ChatMessage.create({
  whisper: ChatMessage.getWhisperRecipients("GM").map(u => u.id),
  content: `<p><strong>Retirada:</strong> ${documento.name} ${motivo}. O ancião vai embora agora.</p>`
});
const conferirPv = () => {
  const pv = documento.actor?.system?.attributes?.hp;
  if (!pv?.max || estado.avisouPv) return;
  if (pv.max - pv.value >= pv.max / 4) {
    estado.avisouPv = true;
    avisar(`perdeu um quarto dos pontos de vida (${pv.value}/${pv.max})`);
  }
};
const conferirRodada = (combate, mudanca) => {
  if (estado.avisouRodada || !mudanca.round || mudanca.round < 4) return;
  if (!combate.combatants.some(c => c.tokenId === documento.id)) return;
  estado.avisouRodada = true;
  avisar("completou a terceira rodada");
};
for (const nome of ["updateActor", "updateActorDelta"]) estado.ganchos.push([nome, Hooks.on(nome, conferirPv)]);
estado.ganchos.push(["updateCombat", Hooks.on("updateCombat", conferirRodada)]);
game.sktRetirada[chave] = estado;
conferirPv();
ui.notifications.info(`Aviso de retirada ligado para ${alvo.name}. Vale até recarregar a página.`);
