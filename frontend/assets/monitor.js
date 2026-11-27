const $ = (id) => document.getElementById(id);
const svgNamespace = "http://www.w3.org/2000/svg";
const stateLabels = { free: "Livre", occupied: "Ocupada", unknown: "Desconhecida" };
let latest = null;
let lastSuccess = 0;
let lastConfirmedTime = null;
let backendAvailable = false;
let layoutSignature = "";
let slotElements = new Map();
let compactElements = new Map();

function svg(name, attributes = {}, text) {
  const element = document.createElementNS(svgNamespace, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text !== undefined) element.textContent = text;
  return element;
}

function createMap(data) {
  const signature = JSON.stringify([data.map, data.spots.map(({ id, label, map_rect }) => [id, label, map_rect])]);
  if (signature === layoutSignature) return;
  layoutSignature = signature;
  slotElements = new Map();
  compactElements = new Map();
  const map = $("parking-map");
  map.replaceChildren();
  $("compact-spots").replaceChildren();
  const { width, height } = data.map;
  map.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const roadCenter = height / 2;
  const clearRoad = !data.spots.some(({ map_rect: r }) => r.y < roadCenter + 30 && r.y + r.height > roadCenter - 30);
  if (clearRoad && data.spots.length) {
    map.append(svg("line", { x1: width * .08, x2: width * .92, y1: roadCenter, y2: roadCenter, class: "road-line" }));
    map.append(svg("text", { x: width / 2, y: roadCenter - 20, "text-anchor": "middle", class: "road-text" }, "CIRCULAÇÃO"));
    map.append(svg("path", { d: `M${width * .4} ${roadCenter + 28}h${width * .2}m-10-7 10 7-10 7`, class: "road-arrow" }));
  }
  for (const spot of data.spots) {
    const r = spot.map_rect;
    const group = svg("g", { class: "slot unknown", "data-spot": spot.id,
      transform: `translate(${r.x} ${r.y}) rotate(${r.rotation_degrees || 0} ${r.width / 2} ${r.height / 2})`,
      role: "img", "aria-label": `${spot.label}: Desconhecida` });
    const title = svg("title", {}, `${spot.label}: Desconhecida`);
    const mark = svg("text", { x: r.width / 2, y: r.height * .66, class: "slot-mark" }, "?");
    const car = svg("g", { class: "slot-car", transform: `translate(${r.width / 2 - 18} ${r.height * .31})`, display: "none" });
    car.append(svg("rect", { x: 0, y: 0, width: 36, height: 56, rx: 8 }),
      svg("path", { d: "M7 9h22l2 12H5zM6 39h24M7 48h22M1 15h-4m38 0h4" }));
    const state = svg("text", { x: r.width / 2, y: r.height - 15, class: "slot-state" }, "Desconhecida");
    group.append(title, svg("rect", { x: 0, y: 0, width: r.width, height: r.height, rx: 10, class: "slot-frame" }),
      svg("text", { x: r.width / 2, y: 28, class: "slot-number" }, spot.id), mark, car, state);
    map.append(group);
    slotElements.set(spot.id, { group, title, mark, car, state });
    const compact = document.createElement("div");
    compact.className = "compact-spot slot unknown";
    const compactId = document.createElement("strong");
    compactId.textContent = spot.id;
    const compactState = document.createElement("span");
    compact.append(compactId, compactState);
    $("compact-spots").append(compact);
    compactElements.set(spot.id, { compact, compactState });
  }
  $("capacity-track").replaceChildren(...data.spots.map(() => document.createElement("span")));
}

function render() {
  if (!latest) return;
  const fresh = backendAvailable && performance.now() - lastSuccess < 5000;
  const validSource = fresh && latest.camera_online && latest.analysis_enabled && latest.reference_ready;
  const counts = { free: 0, occupied: 0, unknown: 0 };
  latest.spots.forEach((spot, index) => {
    const state = validSource && Object.hasOwn(stateLabels, spot.state) ? spot.state : "unknown";
    counts[state]++;
    const item = slotElements.get(spot.id);
    item.group.setAttribute("class", `slot ${state}`);
    item.group.setAttribute("aria-label", `${spot.label}: ${stateLabels[state]}`);
    item.title.textContent = `${spot.label}: ${stateLabels[state]}`;
    item.state.textContent = stateLabels[state];
    item.mark.textContent = state === "free" ? "P" : "?";
    item.mark.setAttribute("display", state === "occupied" ? "none" : "inline");
    item.car.setAttribute("display", state === "occupied" ? "inline" : "none");
    const compact = compactElements.get(spot.id);
    compact.compact.className = `compact-spot slot ${state}`;
    compact.compactState.textContent = stateLabels[state];
    $("capacity-track").children[index].className = state;
    $("capacity-track").children[index].style.flex = "1";
  });
  $("total-count").textContent = latest.spots.length;
  $("free-count").textContent = validSource ? counts.free : "—";
  $("occupied-count").textContent = counts.occupied;
  $("unknown-count").textContent = counts.unknown;
  $("live-indicator").classList.toggle("online", Boolean(validSource));
  $("availability").classList.toggle("caution", !validSource || (counts.free === 0 && counts.unknown > 0));
  $("availability").classList.toggle("full", Boolean(validSource && counts.free === 0 && counts.unknown === 0 && latest.spots.length));
  let connection, title, detail, guidance;
  if (!fresh) {
    connection = "Sistema desconectado"; title = "Leitura indisponível";
    detail = "A disponibilidade será atualizada quando a conexão voltar.";
    guidance = "Reconectando automaticamente. Confira a rede do computador.";
  } else if (!latest.camera_online) {
    connection = "Câmera sem sinal"; title = "Aguardando a câmera";
    detail = "As vagas ficam desconhecidas até recebermos novas imagens.";
    guidance = "Confira se a câmera está ligada e conectada à rede do projeto.";
  } else if (!latest.reference_ready || !latest.analysis_enabled) {
    connection = "Preparando monitoramento"; title = "Leitura em preparação";
    detail = "A câmera está conectada. O monitoramento ainda precisa ser iniciado.";
    guidance = !latest.reference_ready ? "Capture a referência com as vagas vazias no painel de configuração."
      : "Ative a análise no painel de configuração para exibir a disponibilidade.";
  } else {
    connection = counts.unknown ? "Ao vivo · Leitura parcial" : "Monitoramento ao vivo";
    title = counts.free === 1 ? "Vaga livre" : counts.free > 1 ? "Vagas livres" : counts.unknown ? "Aguardando confirmação" : "Estacionamento ocupado";
    detail = counts.free ? "Procure uma vaga sinalizada em verde." : counts.unknown ? "Há vagas sem leitura confirmada no momento." : "Nenhuma vaga livre confirmada no momento.";
    guidance = counts.unknown ? "Amarelo indica uma leitura desconhecida; aguarde a confirmação."
      : "Confira o número no mapa e a sinalização da sua vaga.";
  }
  if (!latest.spots.length) { title = "Sem vagas cadastradas"; detail = "Configure as vagas para iniciar o monitoramento."; }
  $("connection-label").textContent = connection;
  $("availability-title").textContent = title;
  $("availability-detail").textContent = detail;
  $("guidance").textContent = guidance;
  const leds = latest.led_transport;
  $("led-connection").textContent = latest.led_mode !== "hardware" ? "Sinalização em simulação"
    : fresh && leds?.connected ? "Sinalização conectada" : "Sinalização sem confirmação";
  $("update-status").textContent = fresh ? `Atualização automática · ${lastConfirmedTime}`
    : `Sem dados recentes${lastConfirmedTime ? ` · Última consulta às ${lastConfirmedTime}` : ""}`;
}

async function poll() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 3000);
  try {
    const response = await fetch("/api/status", { cache: "no-store", signal: controller.signal });
    if (!response.ok) throw new Error("Consulta indisponível");
    const data = await response.json();
    if (!Array.isArray(data.spots) || !data.map || !(data.map.width > 0) || !(data.map.height > 0)) throw new Error("Cadastro indisponível");
    createMap(data);
    latest = data;
    lastSuccess = performance.now();
    lastConfirmedTime = new Date().toLocaleTimeString("pt-BR");
    backendAvailable = true;
  } catch {
    backendAvailable = false;
    if (!latest) {
      $("connection-label").textContent = "Sistema desconectado";
      $("availability-title").textContent = "Aguardando conexão";
      $("availability-detail").textContent = "O painel tenta conectar novamente automaticamente.";
      $("guidance").textContent = "Confira se o programa do estacionamento está em execução.";
      $("availability").classList.add("caution");
      $("update-status").textContent = "Sem dados recentes";
      $("led-connection").textContent = "Sinalização sem confirmação";
    }
  } finally {
    clearTimeout(timeout);
    render();
    setTimeout(poll, 1000);
  }
}

$("fullscreen").addEventListener("click", async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch { $("fullscreen").title = "Use F11 para alternar tela cheia"; }
});
document.addEventListener("fullscreenchange", () => {
  const label = document.fullscreenElement ? "Sair da tela cheia" : "Entrar em tela cheia";
  $("fullscreen").title = label;
  $("fullscreen").setAttribute("aria-label", label);
});
function tick() {
  const now = new Date();
  $("clock").textContent = now.toLocaleTimeString("pt-BR");
  $("clock").dateTime = now.toISOString();
  if (latest && backendAvailable && performance.now() - lastSuccess >= 5000) render();
}
tick();
setInterval(tick, 500);
poll();
