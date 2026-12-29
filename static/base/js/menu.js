const botao = document.getElementById("botao-menu");
const menu = document.getElementById("menu");

function alternar(aberto) {
  menu.classList.toggle("aberto", aberto);
  botao.setAttribute("aria-expanded", aberto);
}

botao.addEventListener("click", (evento) => {
  evento.stopPropagation();
  alternar(true);
  menu.querySelector("a").focus();
});

document.addEventListener("click", (evento) => {
  if (!menu.contains(evento.target)) alternar(false);
});

document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && menu.classList.contains("aberto")) {
    alternar(false);
    botao.focus();
  }
});

menu.querySelector(".fechar").addEventListener("click", () => {
  alternar(false);
  botao.focus();
});
