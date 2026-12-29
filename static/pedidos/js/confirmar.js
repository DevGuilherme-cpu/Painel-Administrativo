document.querySelectorAll("[data-confirmar]").forEach((botao) => {
  botao.addEventListener("click", (evento) => {
    if (!confirm(botao.dataset.confirmar)) evento.preventDefault();
  });
});
