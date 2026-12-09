(() => {
  const $ = (id) => document.getElementById(id);

  const textInput = $("textInput");
  const statTotal = $("statTotal");
  const statNoBreak = $("statNoBreak");
  const statEta = $("statEta");
  const delaySec = $("delaySec");
  const intervalMs = $("intervalMs");
  const chkJitter = $("chkJitter");
  const chkPunct = $("chkPunct");
  const btnStart = $("btnStart");
  const btnStartLabel = $("btnStartLabel");
  const btnResume = $("btnResume");
  const btnStop = $("btnStop");
  const btnPaste = $("btnPaste");
  const btnClear = $("btnClear");
  const btnTopmost = $("btnTopmost");
  const statusText = $("statusText");
  const progressPct = $("progressPct");
  const progressFill = $("progressFill");
  const railDot = $("railDot");
  const railStatus = $("railStatus");
  const railFootSub = $("railFootSub");
  const customMeta = $("customMeta");
  const paramInterval = $("paramInterval");
  const chipJitter = $("chipJitter");
  const chipPunct = $("chipPunct");

  const PRESETS = {
    natural: { label: "自然打字", interval: 28, jitter: true, punct: true },
    fast: { label: "极速录入", interval: 8, jitter: false, punct: false },
    human: { label: "拟真思考", interval: 55, jitter: true, punct: true },
  };

  let pollTimer = null;
  let isBusy = false;
  let canResume = false;
  let resumeTextSnapshot = "";

  const api = () => window.pywebview && window.pywebview.api;

  function normalizedText() {
    return (textInput.value || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  }

  function updateStats() {
    const t = normalizedText();
    const total = t.length;
    const noBreak = t.replace(/\n/g, "").length;
    const ms = Math.max(0, Number(intervalMs.value) || 0);
    const punctCount = (t.match(/[，。！？；：、,.!?;:\n]/g) || []).length;
    const extraSec = chkPunct.checked ? punctCount * Math.min(0.14, (ms / 1000) * 2.1) : 0;
    const estSec = Math.round((total * ms) / 1000 + extraSec);

    statTotal.textContent = `${total} 字`;
    statNoBreak.textContent = `不含换行 ${noBreak}`;
    statEta.textContent = estSec < 60
      ? `预计 ${estSec} 秒`
      : `预计 ${Math.floor(estSec / 60)} 分 ${estSec % 60} 秒`;

    customMeta.textContent = `${ms}ms`;
    if (!isBusy) {
      railFootSub.textContent = `待机中 · ${total} 字`;
    }
  }

  function flashElement(el) {
    if (!el) return;
    el.classList.remove("flash-change");
    void el.offsetWidth;
    el.classList.add("flash-change");
    clearTimeout(el._flashTimer);
    el._flashTimer = setTimeout(() => {
      el.classList.remove("flash-change");
    }, 1150);
  }

  function selectPreset(name) {
    document.querySelectorAll(".preset-item").forEach((btn) => {
      btn.setAttribute("aria-pressed", btn.dataset.preset === name ? "true" : "false");
    });

    if (name === "custom") {
      flashElement(paramInterval);
      flashElement(chipJitter);
      flashElement(chipPunct);
      intervalMs.focus();
      intervalMs.select();
      statusText.textContent = "自定义模式 · 可在下方自由调整间隔、抖动与停顿";
      return;
    }

    const p = PRESETS[name];
    if (!p) return;

    const prevInterval = Number(intervalMs.value);
    const prevJitter = chkJitter.checked;
    const prevPunct = chkPunct.checked;

    intervalMs.value = String(p.interval);
    chkJitter.checked = p.jitter;
    chkPunct.checked = p.punct;
    updateStats();

    const changedParts = [];
    if (prevInterval !== p.interval) {
      flashElement(paramInterval);
      changedParts.push(`间隔 ${p.interval}ms`);
    }
    if (prevJitter !== p.jitter) {
      flashElement(chipJitter);
      changedParts.push(p.jitter ? "开启抖动" : "关闭抖动");
    }
    if (prevPunct !== p.punct) {
      flashElement(chipPunct);
      changedParts.push(p.punct ? "开启停顿" : "关闭停顿");
    }

    // 即使重复点当前预设，也轻闪间隔栏提示当前参数位置
    if (changedParts.length === 0) {
      flashElement(paramInterval);
      statusText.textContent = `当前已是「${p.label}」：每字 ${p.interval}ms`;
    } else {
      statusText.textContent = `已切换「${p.label}」：${changedParts.join(" · ")}`;
    }
  }

  function markCustomIfNeeded() {
    const ms = Number(intervalMs.value);
    const j = chkJitter.checked;
    const p = chkPunct.checked;
    let matched = "custom";
    for (const [k, v] of Object.entries(PRESETS)) {
      if (v.interval === ms && v.jitter === j && v.punct === p) {
        matched = k;
        break;
      }
    }
    document.querySelectorAll(".preset-item").forEach((btn) => {
      btn.setAttribute("aria-pressed", btn.dataset.preset === matched ? "true" : "false");
    });
    updateStats();
  }

  function updateResumeUI(available) {
    canResume = Boolean(available);
    btnResume.hidden = !canResume;
    btnResume.disabled = isBusy || !canResume;
    btnStartLabel.textContent = canResume ? "重新开始" : "开始模拟打字";
  }

  function clearResumeState() {
    if (!canResume && !resumeTextSnapshot) return;
    resumeTextSnapshot = "";
    updateResumeUI(false);
    api()?.reset_resume();
  }

  function setBusyUI(busy) {
    isBusy = busy;
    btnStart.disabled = busy;
    btnResume.disabled = busy || !canResume;
    btnStop.disabled = !busy;
    textInput.readOnly = busy;
    btnPaste.disabled = busy;
    btnClear.disabled = busy;
    delaySec.disabled = busy;
    intervalMs.disabled = busy;
    chkJitter.disabled = busy;
    chkPunct.disabled = busy;
  }

  function applyStatus(st) {
    if (!st) return;
    const phase = st.phase || "idle";
    const total = st.total || 0;
    const typed = st.typed || 0;
    const pct = total > 0 ? Math.min(100, Math.round((typed / total) * 100)) : 0;

    statusText.textContent = st.message || "就绪";
    progressPct.textContent = `${pct}%`;
    progressFill.style.width = `${pct}%`;

    railDot.classList.remove("busy", "stopped");
    if (phase === "countdown") {
      updateResumeUI(false);
      setBusyUI(true);
      railDot.classList.add("busy");
      railStatus.textContent = `倒计时 ${Number(st.remaining || 0).toFixed(1)}s`;
      railFootSub.textContent = "请点击目标输入框";
    } else if (phase === "typing") {
      updateResumeUI(false);
      setBusyUI(true);
      railDot.classList.add("busy");
      railStatus.textContent = "正在模拟打字";
      railFootSub.textContent = `${typed} / ${total} 字 (${pct}%)`;
    } else if (phase === "done") {
      resumeTextSnapshot = "";
      updateResumeUI(false);
      setBusyUI(false);
      railStatus.textContent = "输入完成";
      railFootSub.textContent = `已完成 · ${total} 字`;
      stopPolling();
    } else if (phase === "stopped") {
      const resumable = Boolean(st.can_resume) && normalizedText() === resumeTextSnapshot;
      setBusyUI(false);
      updateResumeUI(resumable);
      railDot.classList.add("stopped");
      railStatus.textContent = resumable ? "已暂停" : "已中止";
      railFootSub.textContent = `已录入 ${typed} / ${total} 字`;
      stopPolling();
    } else {
      updateResumeUI(false);
      setBusyUI(false);
      railStatus.textContent = "就绪";
      updateStats();
      stopPolling();
    }
  }

  function startPolling() {
    if (pollTimer) return;
    pollTimer = setInterval(async () => {
      const a = api();
      if (!a) return;
      try {
        const st = await a.get_status();
        applyStatus(st);
      } catch (_) {}
    }, 90);
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  // ---- 绑定事件 ----
  $("btnClose").addEventListener("click", () => api()?.win_close());
  $("btnMin").addEventListener("click", () => api()?.win_min());
  $("btnMax").addEventListener("click", () => api()?.win_max());

  // 原生无边框拖拽（复用 blog-desk / 手机互通 方案，禁止冒泡重复触发）
  document.querySelectorAll("[data-drag-region]").forEach((el) => {
    el.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      if (e.target.closest("button, input, textarea, label, a")) return;
      e.stopPropagation();
      if (e.detail === 2) {
        api()?.win_max();
        return;
      }
      api()?.win_begin_drag();
    });
  });

  // 四边四角原生缩放
  document.querySelectorAll(".resize-edge").forEach((el) => {
    el.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      api()?.win_begin_resize(el.dataset.edge);
    });
  });

  // 预设切换
  document.querySelectorAll(".preset-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (isBusy) return;
      selectPreset(btn.dataset.preset);
    });
  });

  textInput.addEventListener("input", () => {
    if (canResume && normalizedText() !== resumeTextSnapshot) {
      clearResumeState();
    }
    updateStats();
  });
  intervalMs.addEventListener("input", markCustomIfNeeded);
  chkJitter.addEventListener("change", markCustomIfNeeded);
  chkPunct.addEventListener("change", markCustomIfNeeded);

  btnTopmost.addEventListener("click", async () => {
    const next = btnTopmost.getAttribute("aria-pressed") !== "true";
    const res = await api()?.win_set_topmost(next);
    if (res && res.ok) {
      btnTopmost.setAttribute("aria-pressed", next ? "true" : "false");
    }
  });

  btnPaste.addEventListener("click", async () => {
    const a = api();
    if (!a) return;
    const res = await a.get_clipboard();
    if (res && res.ok && res.text) {
      textInput.value = res.text;
      clearResumeState();
      updateStats();
      statusText.textContent = `已从剪贴板导入 ${normalizedText().length} 字`;
    } else {
      statusText.textContent = "剪贴板里当前没有文本内容";
    }
  });

  btnClear.addEventListener("click", () => {
    textInput.value = "";
    clearResumeState();
    progressPct.textContent = "0%";
    progressFill.style.width = "0%";
    statusText.textContent = "已清空";
    updateStats();
  });

  btnStart.addEventListener("click", async () => {
    const a = api();
    if (!a) return;
    const txt = normalizedText();
    if (!txt) {
      statusText.textContent = "请先输入或粘贴需要录入的文本";
      textInput.focus();
      return;
    }
    resumeTextSnapshot = txt;
    updateResumeUI(false);
    const res = await a.start_typing(
      txt,
      Number(delaySec.value) || 3,
      Number(intervalMs.value) || 0,
      chkJitter.checked,
      chkPunct.checked
    );
    if (res && res.ok) {
      setBusyUI(true);
      startPolling();
    } else if (res && res.error) {
      statusText.textContent = res.error;
    }
  });

  btnResume.addEventListener("click", async () => {
    const a = api();
    if (!a) return;
    const txt = normalizedText();
    if (!txt) return;
    resumeTextSnapshot = txt;
    const res = await a.resume_typing(
      txt,
      Number(delaySec.value) || 3,
      Number(intervalMs.value) || 0,
      chkJitter.checked,
      chkPunct.checked
    );
    if (res && res.ok) {
      updateResumeUI(false);
      setBusyUI(true);
      startPolling();
    } else if (res && res.error) {
      clearResumeState();
      statusText.textContent = res.error;
    }
  });

  btnStop.addEventListener("click", async () => {
    await api()?.stop_typing();
    statusText.textContent = "正在停止…";
  });

  updateStats();
})();
