// M-01 Painel de Relógios: marca ou apaga segmentos e redesenha a página do painel.
const MOD = "skt-remix-ptbr";
const journal = game.journal.find(j => j.flags?.[MOD]?.code === "J0.R");
if (!journal) return ui.notifications.warn("Importe a aventura do Ato 0: falta o Painel de Relógios.");
const pagina = journal.pages.contents[0];
const relogios = [
  ["cranios", "Crânios de Ayla", 6], ["escamas", "Pacto das Escamas", 6], ["guh", "Fúria: Guh", 4],
  ["kayalithica", "Fúria: Kayalithica", 4], ["storvald", "Fúria: Storvald", 4], ["zalto", "Fúria: Zalto", 4],
  ["sansuri", "Fúria: Sansuri", 4], ["trono", "Trono em Ruínas", 6], ["kraken", "Maré do Kraken", 4]
];
const estado = foundry.utils.deepClone(pagina.flags?.[MOD]?.relogios ?? {});
const desenho = (n, max) => "●".repeat(n) + "○".repeat(max - n);
const opcoes = relogios.map(([id, nome, max]) =>
  `<option value="${id}">${nome} ${desenho(estado[id] ?? 0, max)}</option>`).join("");
const resposta = await foundry.applications.api.DialogV2.wait({
  window: { title: "Painel de Relógios" },
  content: `<label>Relógio <select name="relogio">${opcoes}</select></label>`,
  buttons: [
    { action: "mais", label: "Avançar", callback: (e, b) => [b.form.elements.relogio.value, 1] },
    { action: "menos", label: "Voltar", callback: (e, b) => [b.form.elements.relogio.value, -1] },
    { action: "abrir", label: "Só abrir", callback: () => ["abrir", 0] }
  ],
  rejectClose: false
});
if (!resposta) return;
const [id, passo] = resposta;
if (passo) {
  const [, nome, max] = relogios.find(r => r[0] === id);
  estado[id] = Math.clamp((estado[id] ?? 0) + passo, 0, max);
  const linhas = relogios.map(([k, n, m]) =>
    `<tr><td>${n}</td><td>${desenho(estado[k] ?? 0, m)}</td></tr>`).join("");
  await pagina.update({
    "text.content": `<p>Use a macro Painel de Relógios para marcar.</p><table>${linhas}</table>`,
    [`flags.${MOD}.relogios`]: estado
  });
  ui.notifications.info(`${nome}: ${estado[id]}/${max}${estado[id] === max ? " (encheu!)" : ""}`);
}
journal.sheet.render(true);
