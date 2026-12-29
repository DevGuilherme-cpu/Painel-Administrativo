// O Django conta as linhas pelo campo TOTAL_FORMS e numera cada uma no lugar de __prefix__.
const total = document.getElementById("id_variacoes-TOTAL_FORMS");
const lista = document.getElementById("variacoes");
const modelo = document.getElementById("variacao-vazia");

document.getElementById("adicionar-variacao").addEventListener("click", () => {
  lista.insertAdjacentHTML("beforeend", modelo.innerHTML.replaceAll("__prefix__", total.value));
  total.value = Number(total.value) + 1;
  lista.lastElementChild.querySelector("select").focus();
});
