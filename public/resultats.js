window.CPoolEscape=window.CPoolEscape||function(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))};
const otherTables = document.querySelector("#otherTables");
const upcomingMatches = document.querySelector("#upcomingMatches");
const cameraButtons = [...document.querySelectorAll(".camera[data-table]")];
const viewer = document.querySelector(".viewer");
const viewerVideo = document.querySelector("#viewerVideo");
const viewerImage = viewerVideo.querySelector("img");
const viewerTitle = document.querySelector("#viewerTitle");
const viewerLink = document.querySelector("#viewerLink");
const viewerStatus = document.querySelector("#viewerStatus");
const tvScore = document.querySelector("#tvScore");
const photo = document.querySelector("#photo");
const enlargedPhoto = photo.querySelector("img");
const roundLabels = {
  r128: "Últims 128",
  r64: "Últims 64",
  r32: "Setzens",
  r16: "Vuitens",
  qf: "Quarts de final",
  sf: "Semifinals",
  final: "Final",
};
let selectedCamera = cameraButtons[0];
const finishBanner = document.querySelector("#finishBanner");
const tournamentNameElements = document.querySelectorAll(
  "[data-tournament-name]",
);
let resultsState = {
  settings: { tournamentName: "Open de Carme", winTarget: 5 },
  scoreboards: [],
};
let previousScores = new Map();
const otherScoreHighlights = new Map();
let previousWinners = new Map();
let hasRenderedResults = false;
let lastStateText = "";
function winTarget(board) {
  const target = Number(board?.winTarget ?? resultsState.settings?.winTarget ?? 5);
  return [4, 5, 6, 7].includes(target) ? target : 5;
}
function resultWinner(board) {
  const target = winTarget(board);
  if (board.homeScore >= target && board.homeScore > board.awayScore)
    return board.homeName;
  if (board.awayScore >= target && board.awayScore > board.homeScore)
    return board.awayName;
  return null;
}
function assigned(board) {
  return Boolean(
    board?.homeName?.trim() && board.homeName !== "JUGADOR LOCAL" &&
    board.awayName?.trim() && board.awayName !== "JUGADOR VISITANT"
  );
}

function broadcastOpen() {
  return navigator.onLine && resultsState.settings?.publicBroadcast?.open === true;
}

function renderViewer() {
  const number = Number(selectedCamera.dataset.table);
  const title = `TV Table ${number}`;
  const poster = selectedCamera.querySelector("img");
  if (viewerImage.src !== poster.src) viewerImage.src = poster.src;
  viewerImage.alt = poster.alt;
  viewerTitle.textContent = title;

  const board = resultsState.scoreboards.find(item => Number(item.id) === number);
  tvScore.hidden = !assigned(board);
  if (!tvScore.hidden) {
    const [home, score, away] = tvScore.children;
    home.textContent = board.homeName;
    score.textContent = `${board.homeScore} – ${board.awayScore}`;
    away.textContent = board.awayName;
  }

  const player = viewerVideo.querySelector("iframe");
  if (!broadcastOpen() || Number(player?.dataset.table) !== number) {
    player?.remove();
    if (broadcastOpen()) {
      const frame = document.createElement("iframe");
      frame.dataset.table = number;
      frame.title = `Emissió de ${title}`;
      frame.allow = "autoplay; fullscreen";
      frame.allowFullscreen = true;
      frame.src = `/tv-directe.html?taula=${number}&embed=1`;
      viewerVideo.append(frame);
    }
  }
  refreshTableLiveStatus();
}

function refreshTableLiveStatus() {
  const player = viewerVideo.querySelector("iframe");
  const video = player?.contentDocument?.querySelector(".tv-video-container video");
  const open = broadcastOpen();
  const live = open && player?.contentWindow?.CPoolBroadcastAllowed === true &&
    Boolean(video && video.readyState >= 2 && video.videoWidth > 0 &&
      !video.ended && video.dataset.reconnecting !== "true");
  viewer.dataset.live = live;
  if (player) player.tabIndex = live ? 0 : -1;
  viewerLink.setAttribute("aria-haspopup", live ? "false" : "dialog");
  viewerLink.href = live
    ? `/tv-directe.html?taula=${selectedCamera.dataset.table}`
    : viewerImage.src;
  const linkText = live ? "Obre l’emissió" : "Amplia la imatge";
  if (viewerLink.textContent !== linkText) viewerLink.textContent = linkText;

  for (const button of cameraButtons) {
    const status = button.querySelector(".state");
    const selected = button === selectedCamera;
    button.dataset.live = selected && live;
    const text = open
      ? selected ? (live ? "En directe" : "Sense senyal") : "Accés obert"
      : "Sense emissió";
    if (status.textContent !== text) status.textContent = text;
    if (selected && viewerStatus && viewerStatus.textContent !== text) viewerStatus.textContent = text;
  }
}

function renderPendingMatches() {
  const escape = window.CPoolEscape;
  const pending = Object.entries(roundLabels).flatMap(([round, label]) =>
    (resultsState.bracketManual?.[round] ?? [])
      .filter(match => match.top && match.bottom && !match.winner && !match.table)
      .map(match => ({ label, top: match.top, bottom: match.bottom })),
  );
  upcomingMatches.innerHTML = pending.slice(0, 6).map(({ label, top, bottom }) =>
    `<li><small>${label}</small><span>${escape(top)} · ${escape(bottom)}</span></li>`,
  ).join("") || '<li class="empty">Encara no hi ha partits pendents.</li>';
  if (pending.length > 6) {
    upcomingMatches.insertAdjacentHTML("beforeend", '<li><a href="/quadrant">Veure tots els enfrontaments al Quadrant</a></li>');
  }
}

function renderOtherScore(board, side, now) {
  const score = board[side + "Score"];
  const previous = previousScores.get(board.id);
  let highlights = otherScoreHighlights.get(board.id);
  if (!previous || !highlights || previous.homeName !== board.homeName || previous.awayName !== board.awayName) {
    highlights = {};
    otherScoreHighlights.set(board.id, highlights);
  } else if (score > previous[side + "Score"]) {
    highlights[side] = now + 5000;
  } else if (score < previous[side + "Score"]) {
    delete highlights[side];
  }
  const remaining = (highlights[side] ?? 0) - now;
  const span = remaining > 0
    ? '<span class="results-point-highlight" style="animation-duration:' + remaining + 'ms">'
    : "<span>";
  return span + window.CPoolEscape(score) + "</span>";
}

function renderResults() {
  tournamentNameElements.forEach((element) => {
    element.textContent =
      resultsState.settings?.tournamentName || "Open de Carme";
  });
  renderViewer();
  renderPendingMatches();
  const escape = window.CPoolEscape;
  const now = performance.now();
  otherTables.innerHTML = resultsState.scoreboards
    .filter(assigned)
    .map(board => {
      const status = resultWinner(board) ? "Final" :
        board.homeScore > 0 || board.awayScore > 0 ? "<b>En joc</b>" : "Assignada";
      return `<li id="taula-${escape(board.id)}"><small>${escape(board.title)} · ${status}</small><span>${escape(board.homeName)} · ${escape(board.awayName)}</span><strong>${renderOtherScore(board, "home", now)}–${renderOtherScore(board, "away", now)}</strong></li>`;
    }).join("") || '<li class="empty">Encara no hi ha marcadors de partits.</li>';
  previousScores = new Map(
    resultsState.scoreboards.map((board) => [
      board.id,
      { homeScore: board.homeScore, awayScore: board.awayScore, homeName: board.homeName, awayName: board.awayName },
    ]),
  );
  previousWinners = new Map(
    resultsState.scoreboards.map((board) => [board.id, resultWinner(board)]),
  );
  hasRenderedResults = true;
}
function showFinishBanner(board, winner) {
  if (!finishBanner || !winner) return;
  finishBanner.hidden = false;
  finishBanner.innerHTML = `<strong>Partit finalitzat</strong><span>${window.CPoolEscape(board.title)}: guanya ${window.CPoolEscape(winner)} (${board.homeScore} - ${board.awayScore})</span>`;
  window.clearTimeout(showFinishBanner.timer);
  showFinishBanner.timer = window.setTimeout(() => {
    finishBanner.hidden = true;
  }, 6000);
}
function detectFinishedMatches(nextState) {
  if (!hasRenderedResults) return;
  (nextState.scoreboards || []).forEach((board) => {
    const oldWinner = previousWinners.get(board.id);
    const target = Number(board.winTarget ?? nextState.settings?.winTarget ?? 5);
    const safeTarget = [4, 5, 6, 7].includes(target) ? target : 5;
    let winner = null;
    if (board.homeScore >= safeTarget && board.homeScore > board.awayScore)
      winner = board.homeName;
    if (board.awayScore >= safeTarget && board.awayScore > board.homeScore)
      winner = board.awayName;
    if (!oldWinner && winner) showFinishBanner(board, winner);
  });
}
function applyState(nextState) {
  const nextText = JSON.stringify(nextState);
  if (nextText === lastStateText) return;
  detectFinishedMatches(nextState);
  lastStateText = nextText;
  resultsState = nextState;
  renderResults();
}
async function refreshResults() {
  const nextState = await fetch(`/api/state?t=${Date.now()}`, {
    cache: "no-store",
  }).then((response) => response.json());
  applyState(nextState);
}
for (const button of cameraButtons) {
  button.addEventListener("click", () => {
    if (button === selectedCamera) return;
    selectedCamera.setAttribute("aria-pressed", "false");
    selectedCamera = button;
    selectedCamera.setAttribute("aria-pressed", "true");
    renderViewer();
  });
}

viewerLink.addEventListener("click", (event) => {
  if (viewer.dataset.live === "true" || event.metaKey || event.ctrlKey ||
      event.shiftKey || event.altKey) return;
  event.preventDefault();
  photo.querySelector("h2").textContent = viewerTitle.textContent;
  enlargedPhoto.src = viewerImage.src;
  enlargedPhoto.alt = viewerImage.alt;
  photo.showModal();
});

viewerImage.addEventListener("click", () => {
  if (viewer.dataset.live !== "true") viewerLink.click();
});

document.querySelector('[data-dialog="sponsors"]').addEventListener("click", () => {
  document.querySelector("#sponsors").showModal();
});

function initResults() {
  window.addEventListener("online", renderViewer);
  window.addEventListener("offline", renderViewer);
  const refresh = () => refreshResults().catch(() => {});
  setInterval(refresh, 2000);
  setInterval(refreshTableLiveStatus, 1000);
  refresh();
  const events = new EventSource("/api/events");
  events.onmessage = (event) => {
    applyState(JSON.parse(event.data));
  };
  events.onerror = refresh;
}
initResults();
