const themeKey = "psb-theme";

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem(themeKey, theme);
}

function statusClass(value) {
  return `status-${String(value || "").replaceAll(" ", "_")}`;
}

function formatDuration(ms) {
  if (ms === null || ms === undefined) return "—";
  if (ms < 1000) return `${ms} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url} failed with ${response.status}`);
  }
  return response.json();
}

function renderRows(tbody, rows, empty, mapper) {
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="muted">${empty}</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map(mapper).join("");
}

async function refreshBoard() {
  const [health, summary, services, deployments, builds] = await Promise.all([
    fetchJson("/health"),
    fetchJson("/api/v1/summary"),
    fetchJson("/api/v1/services?per_page=20"),
    fetchJson("/api/v1/deployments?per_page=8"),
    fetchJson("/api/v1/builds?per_page=8"),
  ]);

  document.getElementById("env-pill").textContent = health.env;
  document.getElementById("health-pill").textContent = health.status;
  document.getElementById("meta-version").textContent = health.version;
  document.getElementById("meta-commit").textContent = health.commit;
  document.getElementById("meta-build").textContent = health.build_time;
  document.getElementById("meta-uptime").textContent = `${health.uptime_seconds}s`;

  document.getElementById("metric-services").textContent = summary.services.total;
  document.getElementById("metric-services-detail").textContent = Object.entries(
    summary.services.by_status || {},
  )
    .map(([key, value]) => `${value} ${key}`)
    .join(" · ");
  document.getElementById("metric-builds").textContent = summary.builds.total;
  document.getElementById("metric-builds-detail").textContent = Object.entries(
    summary.builds.by_status || {},
  )
    .map(([key, value]) => `${value} ${key}`)
    .join(" · ");
  const staging = summary.deployments.staging || {};
  const production = summary.deployments.production || {};
  document.getElementById("metric-staging").textContent = Object.values(staging).reduce(
    (sum, value) => sum + value,
    0,
  );
  document.getElementById("metric-production").textContent = Object.values(production).reduce(
    (sum, value) => sum + value,
    0,
  );

  renderRows(
    document.getElementById("services-body"),
    services.data,
    "No services yet.",
    (row) => `<tr>
      <td>${row.name}</td>
      <td>${row.owner}</td>
      <td class="${statusClass(row.status)}">${row.status}</td>
      <td class="mono">${row.slug}</td>
    </tr>`,
  );
  renderRows(
    document.getElementById("deployments-body"),
    deployments.data,
    "No deployments yet.",
    (row) => `<tr>
      <td>${row.environment}</td>
      <td>${row.version}</td>
      <td class="${statusClass(row.status)}">${row.status}</td>
      <td>${row.deployed_at}</td>
    </tr>`,
  );
  renderRows(
    document.getElementById("builds-body"),
    builds.data,
    "No builds yet.",
    (row) => `<tr>
      <td class="mono">${row.commit_sha}</td>
      <td>${row.branch}</td>
      <td class="${statusClass(row.status)}">${row.status}</td>
      <td>${formatDuration(row.duration_ms)}</td>
    </tr>`,
  );
}

document.getElementById("theme-toggle").addEventListener("click", () => {
  const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
  applyTheme(next);
});

applyTheme(localStorage.getItem(themeKey) || "dark");
refreshBoard().catch((error) => {
  console.error(error);
});
setInterval(() => {
  refreshBoard().catch((error) => {
    console.error(error);
  });
}, 10000);
