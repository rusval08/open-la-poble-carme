window.CPoolEscape=window.CPoolEscape||function(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))};
const otherTables = document.querySelector("#otherTables");
const finishBanner = document.querySelector("#finishBanner");
const tournamentNameElements = document.querySelectorAll(
  "[data-tournament-name]",
);
let resultsState = {
  settings: { tournamentName: "Open la Pobla", winTarget: 5 },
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
const tvCards = [...document.querySelectorAll(".results-tv-card")];

function renderTvTables() {
  for (const [index, card] of tvCards.entries()) {
    const number = index + 1;
    const board = resultsState.scoreboards.find(item => Number(item.id) === number);
    const scoreboard = card.querySelector(".results-tv-score");
    const hasMatch = Boolean(
      board?.homeName?.trim() && board.homeName !== "JUGADOR LOCAL" &&
      board.awayName?.trim() && board.awayName !== "JUGADOR VISITANT"
    );
    scoreboard.hidden = !hasMatch;
    if (hasMatch) {
      const [home, score, away] = scoreboard.children;
      home.textContent = board.homeName;
      away.textContent = board.awayName;
      score.textContent = `${board.homeScore} — ${board.awayScore}`;
    }

    const video = card.querySelector(".results-tv-video");
    const frame = video.querySelector("iframe");
    const open = resultsState.settings?.publicBroadcast?.open === true;
    if (!open) {
      frame?.remove();
      setTableLive(card, false);
    } else if (!frame) {
      const player = document.createElement("iframe");
      player.title = `Emissió de TV Table ${number}`;
      player.allow = "autoplay; fullscreen";
      player.allowFullscreen = true;
      player.src = `/tv-directe.html?taula=${number}&embed=1`;
      video.append(player);
    }
  }
}

function setTableLive(card, live) {
  if (card.classList.contains("broadcast-open") === live) return;
  card.classList.toggle("broadcast-open", live);
  card.querySelector(".results-tv-status").textContent = live ? "En directe" : "Sense emissió";
}

function refreshTableLiveStatus() {
  for (const card of tvCards) {
    const player = card.querySelector(".results-tv-video iframe");
    const frameDocument = player?.contentDocument;
    const video = frameDocument?.querySelector(".tv-video-container video");
    const live = player?.contentWindow?.CPoolBroadcastAllowed === true &&
      Boolean(video && video.readyState >= 2 && video.videoWidth > 0 &&
        !video.ended && video.dataset.reconnecting !== "true");
    setTableLive(card, live);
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
      resultsState.settings?.tournamentName || "Open la Pobla";
  });
  renderTvTables();
  const escape = window.CPoolEscape;
  const now = performance.now();
  otherTables.innerHTML = resultsState.scoreboards
    .filter(board => ![1, 2].includes(Number(board.id)))
    .map(board => `<div class="results-table-row" id="taula-${escape(board.id)}"><span>${escape(board.title)}</span><span>${escape(board.homeName)} – ${escape(board.awayName)}</span><strong>${renderOtherScore(board, "home", now)} – ${renderOtherScore(board, "away", now)}</strong></div>`)
    .join("") || "<p>Encara no hi ha resultats.</p>";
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
function initResults() {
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
