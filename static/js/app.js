/**
 * app.js
 * ======
 * Front-end logic for the Port Status Checker web UI.
 * Handles mode toggling, form submission, calling /api/scan, and
 * rendering the patch-panel "jack grid" of port results.
 */

(() => {
  const form = document.getElementById("scan-form");
  const modeSingleBtn = document.getElementById("mode-single");
  const modeRangeBtn = document.getElementById("mode-range");
  const singleField = document.getElementById("single-field");
  const rangeFields = document.getElementById("range-fields");
  const threadsField = document.getElementById("threads-field");

  const portInput = document.getElementById("port");
  const startInput = document.getElementById("start");
  const endInput = document.getElementById("end");
  const hostInput = document.getElementById("host");
  const timeoutInput = document.getElementById("timeout");
  const threadsInput = document.getElementById("threads");
  const saveTxtCheck = document.getElementById("save-txt");
  const saveCsvCheck = document.getElementById("save-csv");

  const scanBtn = document.getElementById("scan-btn");
  const errorStrip = document.getElementById("error-strip");

  const readout = document.getElementById("readout");
  const roHost = document.getElementById("ro-host");
  const roIp = document.getElementById("ro-ip");
  const roOpen = document.getElementById("ro-open");
  const roClosed = document.getElementById("ro-closed");

  const emptyState = document.getElementById("empty-state");
  const jackGrid = document.getElementById("jack-grid");
  const downloads = document.getElementById("downloads");

  let mode = "single";

  function setMode(next) {
    mode = next;
    const isSingle = mode === "single";
    modeSingleBtn.classList.toggle("active", isSingle);
    modeRangeBtn.classList.toggle("active", !isSingle);
    singleField.classList.toggle("hidden", !isSingle);
    rangeFields.classList.toggle("hidden", isSingle);
    threadsField.classList.toggle("hidden", isSingle);
  }

  modeSingleBtn.addEventListener("click", () => setMode("single"));
  modeRangeBtn.addEventListener("click", () => setMode("range"));

  function showError(message) {
    errorStrip.textContent = message;
    errorStrip.classList.add("show");
  }

  function clearError() {
    errorStrip.textContent = "";
    errorStrip.classList.remove("show");
  }

  function buildJack(port, service, state) {
    const jack = document.createElement("div");
    jack.className = `jack ${state}`;
    jack.dataset.port = port;

    const led = document.createElement("div");
    led.className = "led";

    const portNum = document.createElement("div");
    portNum.className = "port-num";
    portNum.textContent = port;

    const svc = document.createElement("div");
    svc.className = "service";
    svc.textContent = service || "";

    const rtt = document.createElement("div");
    rtt.className = "rtt";

    jack.appendChild(led);
    jack.appendChild(portNum);
    jack.appendChild(svc);
    jack.appendChild(rtt);
    return jack;
  }

  function renderPendingGrid(ports) {
    jackGrid.innerHTML = "";
    emptyState.style.display = "none";
    ports.forEach((p, i) => {
      const jack = buildJack(p, "", "scanning");
      jack.style.animationDelay = `${Math.min(i * 6, 400)}ms`;
      jackGrid.appendChild(jack);
    });
  }

  function renderResults(results) {
    results.forEach((r) => {
      const jack = jackGrid.querySelector(`.jack[data-port="${r.port}"]`);
      if (!jack) return;
      jack.classList.remove("scanning");
      jack.classList.add(r.is_open ? "open" : "closed");
      jack.querySelector(".service").textContent = r.service;
      jack.querySelector(".rtt").textContent = `${r.response_time_ms.toFixed(1)} ms`;
    });
  }

  function renderDownloads(links) {
    downloads.innerHTML = "";
    const entries = Object.entries(links || {});
    if (entries.length === 0) {
      downloads.classList.remove("show");
      return;
    }
    entries.forEach(([kind, href]) => {
      const a = document.createElement("a");
      a.href = href;
      a.textContent = `Download .${kind}`;
      downloads.appendChild(a);
    });
    downloads.classList.add("show");
  }

  function validateClientSide() {
    if (!hostInput.value.trim()) {
      return "Enter a target host or IP address.";
    }
    if (mode === "single") {
      if (!portInput.value) return "Enter a port number.";
    } else {
      if (!startInput.value || !endInput.value) {
        return "Enter both a start and end port for a range scan.";
      }
      if (Number(startInput.value) > Number(endInput.value)) {
        return "Start port cannot be greater than end port.";
      }
    }
    return null;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();

    const clientError = validateClientSide();
    if (clientError) {
      showError(clientError);
      return;
    }

    const payload = {
      host: hostInput.value.trim(),
      mode,
      timeout: parseFloat(timeoutInput.value) || 1.0,
      threads: parseInt(threadsInput.value, 10) || 100,
      save_txt: saveTxtCheck.checked,
      save_csv: saveCsvCheck.checked,
    };

    let pendingPorts = [];
    if (mode === "single") {
      payload.port = parseInt(portInput.value, 10);
      pendingPorts = [payload.port];
    } else {
      payload.start = parseInt(startInput.value, 10);
      payload.end = parseInt(endInput.value, 10);
      pendingPorts = [];
      for (let p = payload.start; p <= payload.end; p++) pendingPorts.push(p);
    }

    scanBtn.disabled = true;
    scanBtn.textContent = "Scanning...";
    readout.classList.remove("show");
    downloads.classList.remove("show");
    renderPendingGrid(pendingPorts);

    try {
      const res = await fetch("/api/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!res.ok || !data.ok) {
        showError(data.error || "Scan failed. Please check your input.");
        jackGrid.innerHTML = "";
        emptyState.style.display = "block";
        return;
      }

      roHost.textContent = data.host;
      roIp.textContent = data.ip_address;
      roOpen.textContent = data.summary.open;
      roClosed.textContent = data.summary.closed;
      readout.classList.add("show");

      renderResults(data.results);
      renderDownloads(data.downloads);
    } catch (err) {
      showError("Could not reach the scan server. Is web_app.py still running?");
      jackGrid.innerHTML = "";
      emptyState.style.display = "block";
    } finally {
      scanBtn.disabled = false;
      scanBtn.textContent = "Run Scan";
    }
  });

  setMode("single");
})();
