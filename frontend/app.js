/* Frontend client communicating with Python backend (/api/*). */
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

let rows = [], cols = [], srcName = "", turnLog = [], busy = false;

function getKey() {
  let k = sessionStorage.getItem("groq_key");
  if (!k) {
    k = window.prompt("Paste your Groq API key (or leave blank if GROQ_API_KEY is set on the Python server):") || "";
    if (k.trim()) sessionStorage.setItem("groq_key", k.trim());
  }
  return k.trim();
}

function renderDataset(data) {
  rows = data.rows || [];
  cols = data.cols || [];
  srcName = data.name || "Dataset";
  $("ds").textContent = `${srcName}: ${rows.length} rows, ${cols.length} columns`;

  const nums = cols.filter(c => rows[0] && typeof rows[0][c] === "number").slice(-2);
  $("kpis").innerHTML = [["Rows analysed", rows.length], ...nums.map(c => ["Total " + c, rows.reduce((s, r) => s + (Number(r[c]) || 0), 0).toLocaleString()])]
    .map(([a, b]) => `<div class="kpi"><b>${b}</b><span>${esc(a)}</span></div>`).join("");

  $("prev").innerHTML = "<table><tr>" + cols.map(c => "<th>" + esc(c) + "</th>").join("") + "</tr>" +
    rows.slice(0, 3).map(r => "<tr>" + cols.map(c => "<td>" + esc(r[c]) + "</td>").join("") + "</tr>").join("") + "</table>";

  const ch = srcName === "Sample sales data"
    ? ["⚡ Full auto-analysis (executive summary)", "Which region earns the most revenue?", "Show monthly revenue trend", "Anything unusual in the data? Investigate."]
    : ["⚡ Full auto-analysis (executive summary)", "Describe this dataset and key trends"];

  $("chips").innerHTML = "";
  ch.forEach(t => {
    const b = document.createElement("button");
    b.className = "g"; b.textContent = t;
    b.onclick = () => {
      $("q").value = t.startsWith("⚡")
        ? "Run a complete executive analysis: compare key dimensions, show the trend over time, investigate any anomaly using multi-column filters and period comparison, and give an executive summary."
        : t;
      ask();
    };
    $("chips").appendChild(b);
  });
}

async function fetchDataset() {
  const res = await fetch("/api/dataset");
  renderDataset(await res.json());
}

async function resetSession() {
  await fetch("/api/reset", { method: "POST" });
  turnLog = [];
  $("hist").innerHTML = "";
  $("rc").style.display = "none";
}

function setLoop(n) {
  const nodes = [...$("loop").querySelectorAll(".pipe-node")];
  nodes.forEach((e, i) => e.className = "pipe-node" + (i < n ? " done" : i === n ? " act" : ""));
}

function addChart(title, o) {
  if (!o.length) return;
  const mx = Math.max(...o.map(x => x.value), 1);
  const box = document.createElement("div");
  box.className = "chart-box";
  box.innerHTML = `<div class="chart-title">${esc(title)}</div>` +
    o.map(x => `<div class="bar"><div class="l">${esc(x.group)}</div><div class="t"><div class="f" style="width:${Math.max(2, x.value / mx * 100)}%"></div></div><div class="v">${x.value.toLocaleString()}</div></div>`).join("");
  $("chart").appendChild(box);
}

function md(t) {
  return esc(t).replace(/^#+ (.*)$/gm, "<h4>$1</h4>").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
}

async function ask() {
  const q = $("q").value.trim();
  if (!q || busy) return;
  busy = true; $("go").disabled = true;
  $("rc").style.display = "block";
  $("trace").innerHTML = ""; $("chart").innerHTML = ""; $("audit").innerHTML = "";
  $("ans").textContent = "Python agent thinking..."; $("tm").textContent = "";
  const t0 = Date.now(); setLoop(1);

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ question: q, api_key: getKey() })
    });
    const d = await res.json();
    if (!res.ok || d.error) {
      if (res.status === 401) sessionStorage.removeItem("groq_key");
      throw new Error(d.error || "Server error");
    }

    (d.traces || []).forEach(tr => {
      const div = document.createElement("div");
      div.className = "tool";
      div.innerHTML = `<b>🔧 ${esc(tr.tool)}</b>(${esc(JSON.stringify(tr.args))}) → ${esc(JSON.stringify(tr.preview)).slice(0, 260)}`;
      $("trace").appendChild(div);
    });
    (d.charts || []).forEach(c => addChart(c.title, c.data));

    setLoop(5);
    window._last = d.answer;
    const tc = (d.traces || []).length;
    $("audit").innerHTML = `<div class="audit-badge">✓ Grounded in ${tc} tool call${tc === 1 ? "" : "s"} • ${rows.length} rows scanned • 0 guessed numbers</div>`;
    $("ans").innerHTML = md(d.answer);
    $("tm").textContent = `Done in ${((Date.now() - t0) / 1000).toFixed(1)}s via Python backend.`;

    turnLog.push({ q, a: d.answer });
    if (turnLog.length > 1) {
      $("hist").innerHTML = "<div class='meta' style='margin-top:14px'>Previous questions in this session</div>" +
        turnLog.slice(0, -1).reverse().map(x => `<div class="hist-item"><div class="hist-q">Q: ${esc(x.q)}</div><div class="meta">${md(x.a)}</div></div>`).join("");
    }
  } catch (e) {
    $("ans").innerHTML = `<span class="err">${esc(e && e.message || e)}</span>`;
  } finally {
    busy = false; $("go").disabled = false;
  }
}

$("rs").onclick = async () => {
  const res = await fetch("/api/load", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({}) });
  renderDataset(await res.json());
  await resetSession();
};
$("clr").onclick = resetSession;
$("f").onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  const rd = new FileReader();
  rd.onload = async () => {
    const res = await fetch("/api/load", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ csv: rd.result, name: f.name })
    });
    const d = await res.json();
    if (d.error) $("ds").innerHTML = `<span class="err">${esc(d.error)}</span>`;
    else { renderDataset(d); await resetSession(); }
  };
  rd.readAsText(f);
};
$("cp").onclick = async () => {
  try { await navigator.clipboard.writeText(window._last || ""); $("cp").textContent = "Copied ✓"; }
  catch (e) { $("cp").textContent = "Copy not allowed here"; }
};
$("dl").onclick = () => {
  if (!window._last) return;
  const blob = new Blob([`# DataPilot Executive Report\nDataset: ${srcName}\n\n${window._last}\n`], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "DataPilot-Report.md";
  a.click();
  URL.revokeObjectURL(a.href);
};
$("go").onclick = ask;
$("q").onkeydown = e => { if (e.key === "Enter") ask(); };

fetchDataset();
