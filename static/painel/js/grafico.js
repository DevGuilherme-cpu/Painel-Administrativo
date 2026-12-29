const vendas = JSON.parse(document.getElementById("dados-vendas").textContent);
const cor = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const inteiro = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const calmo = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Linha tracejada que acompanha o mouse.
const guia = {
  id: "guia",
  beforeDatasetsDraw({ ctx, chartArea, tooltip }) {
    if (!tooltip?.opacity) return;
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = "rgb(255 255 255 / 35%)";
    ctx.beginPath();
    ctx.moveTo(tooltip.caretX, chartArea.top);
    ctx.lineTo(tooltip.caretX, chartArea.bottom);
    ctx.stroke();
    ctx.restore();
  },
};

function preenchimento({ chart: { ctx, chartArea } }) {
  if (!chartArea) return "transparent";
  const g = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
  g.addColorStop(0, "rgb(212 175 55 / 42%)");
  g.addColorStop(0.6, "rgb(212 175 55 / 10%)");
  g.addColorStop(1, "rgb(212 175 55 / 0%)");
  return g;
}

// Espera a fonte: o canvas não se redesenha sozinho quando ela chega.
document.fonts.load("500 12px Manrope").finally(() => {
  Chart.defaults.color = cor("--cinza");
  Chart.defaults.font = { family: "Manrope, system-ui, sans-serif", size: 12, weight: 500 };
  new Chart("grafico-vendas", {
    type: "line",
    data: {
      labels: vendas.map((p) => p.dia),
      datasets: [{
        data: vendas.map((p) => p.total),
        borderColor: cor("--dourado"), borderWidth: 2,
        cubicInterpolationMode: "monotone", // suaviza sem inventar picos nem valores negativos
        fill: true, backgroundColor: preenchimento,
        pointRadius: 0, pointHitRadius: 20, pointHoverRadius: 5,
        pointHoverBackgroundColor: cor("--dourado"), pointHoverBorderColor: "#fff", pointHoverBorderWidth: 2,
      }],
    },
    options: {
      maintainAspectRatio: false,
      animation: calmo ? false : { duration: 500 },
      interaction: { mode: "index", intersect: false },
      layout: { padding: { top: 8, right: 6 } },
      plugins: {
        legend: { display: false },
        tooltip: {
          displayColors: false, backgroundColor: "#262626", borderColor: "rgb(255 255 255 / 16%)", borderWidth: 1, cornerRadius: 10, padding: 12, caretSize: 0, caretPadding: 12,
          titleColor: cor("--cinza"), titleFont: { weight: 500, size: 12 }, bodyColor: cor("--texto"), bodyFont: { weight: 700, size: 15 },
          callbacks: { label: (i) => reais.format(i.parsed.y) },
        },
      },
      scales: {
        x: { border: { display: false }, grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 22 } },
        y: { beginAtZero: true, border: { display: false }, grid: { color: "rgb(255 255 255 / 5%)" }, ticks: { maxTicksLimit: 5, padding: 10, callback: (v) => inteiro.format(v) } },
      },
    },
    plugins: [guia],
  });
});
