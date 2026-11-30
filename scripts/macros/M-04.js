// M-04 Versão do lorde: mostra o grupo de tokens da versão escolhida e esconde os outros dois.
const MOD = "skt-remix-ptbr";
if (!canvas.scene) return ui.notifications.warn("Abra a cena do covil.");
const doLorde = canvas.scene.tokens.filter(t => t.flags?.[MOD]?.versao);
if (!doLorde.length) return ui.notifications.warn("Esta cena não tem tokens de lorde.");
const escolha = await foundry.applications.api.DialogV2.wait({
  window: { title: "Versão do lorde" },
  content: "<p>Qual versão revelar nesta cena?</p>",
  buttons: ["n8", "n10", "n12"].map(v => ({ action: v, label: v })),
  rejectClose: false
});
if (!escolha) return;
const mudancas = doLorde.map(t => ({ _id: t.id, hidden: t.flags[MOD].versao !== escolha }));
await canvas.scene.updateEmbeddedDocuments("Token", mudancas);
ui.notifications.info(`Versão ${escolha}: ${mudancas.filter(m => !m.hidden).length} tokens revelados.`);
