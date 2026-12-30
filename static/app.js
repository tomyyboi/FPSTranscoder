(() => {
  const { t, setLang, getLang, applyStaticTranslations } = window.i18n;

  const selectLang = document.getElementById("select-lang");
  const inputSource = document.getElementById("input-source");
  const inputAi = document.getElementById("input-ai");
  const dropSource = document.getElementById("drop-source");
  const dropAi = document.getElementById("drop-ai");
  const nameSource = document.getElementById("name-source");
  const nameAi = document.getElementById("name-ai");
  const btnAnalyze = document.getElementById("btn-analyze");
  const analyzeStatus = document.getElementById("analyze-status");
  const selectTargetFps = document.getElementById("select-target-fps");
  const targetFpsWrap = document.getElementById("target-fps-wrap");
  const selectSourceFps = document.getElementById("select-source-fps");
  const sourceFpsWrap = document.getElementById("source-fps-wrap");

  const panelAnalysis = document.getElementById("panel-analysis");
  const panelOptions = document.getElementById("panel-options");
  const panelProgress = document.getElementById("panel-progress");

  const checkAudio = document.getElementById("check-audio");
  const audioLabel = document.getElementById("audio-label");
  const audioHint = document.getElementById("audio-hint");
  const selectQuality = document.getElementById("select-quality");
  const selectCodec = document.getElementById("select-codec");
  const btnProcess = document.getElementById("btn-process");

  const progressLabel = document.getElementById("progress-label");
  const progressPercent = document.getElementById("progress-percent");
  const progressBar = document.getElementById("progress-bar");
  const statFrames = document.getElementById("stat-frames");
  const statFps = document.getElementById("stat-fps");
  const statSpeed = document.getElementById("stat-speed");
  const statEta = document.getElementById("stat-eta");

  const resultBox = document.getElementById("result-box");
  const resultFilename = document.getElementById("result-filename");
  const resultVerify = document.getElementById("result-verify");
  const btnDownload = document.getElementById("btn-download");
  const btnCleanupJob = document.getElementById("btn-cleanup-job");
  const btnCleanupAll = document.getElementById("btn-cleanup-all");
  const errorBox = document.getElementById("error-box");

  let sourceFile = null;
  let aiFiles = [];
  let aiIsSequence = false;
  let currentJobId = null;
  let eventSource = null;
  let lastAnalysisData = null;
  let lastSourceMeta = null;
  let lastOutputMeta = null;

  const IMAGE_EXTS = new Set([".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"]);

  // Init language
  selectLang.value = getLang();
  applyStaticTranslations();

  selectLang.addEventListener("change", () => {
    setLang(selectLang.value);
  });

  document.addEventListener("langchange", () => {
    if (!sourceFile) nameSource.textContent = t("drop_source_empty");
    if (aiFiles.length === 0) {
      nameAi.textContent = t("drop_ai_empty");
    } else if (aiFiles.length > 1) {
      nameAi.textContent = t("images_selected", { count: aiFiles.length, first: aiFiles[0].name });
    }
    if (lastAnalysisData) renderAnalysis(lastAnalysisData);
    updateAudioControl(lastSourceMeta);
    if (lastOutputMeta) renderOutputVerify(lastOutputMeta);
  });

  function getExt(name) {
    const i = name.lastIndexOf(".");
    return i >= 0 ? name.slice(i).toLowerCase() : "";
  }

  function detectSequence(files) {
    if (!files.length) return false;
    if (files.length === 1) {
      const ext = getExt(files[0].name);
      return ext === ".zip" || IMAGE_EXTS.has(ext);
    }
    return files.some((f) => IMAGE_EXTS.has(getExt(f.name)));
  }

  function formatEta(seconds) {
    if (seconds === null || seconds === undefined || !isFinite(seconds)) return "—";
    const s = Math.max(0, Math.round(seconds));
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return m > 0 ? `${m}m ${String(rem).padStart(2, "0")}s` : `${rem}s`;
  }

  function updateAnalyzeReady() {
    btnAnalyze.disabled = aiFiles.length === 0;
    const hasSource = Boolean(sourceFile);
    selectTargetFps.disabled = hasSource;
    targetFpsWrap.classList.toggle("disabled", hasSource);
    sourceFpsWrap.classList.toggle("hidden", !aiIsSequence);
  }

  function updateAudioControl(sourceMeta) {
    const isPngOut = selectCodec.value === "png_seq";
    if (isPngOut) {
      checkAudio.disabled = true;
      checkAudio.checked = false;
      audioHint.textContent = t("audio_hint_png");
      return;
    }
    if (audioLabel) {
      audioLabel.textContent = !sourceFile ? t("audio_keep_ai") : t("audio_remux_source");
    }
    if (sourceMeta && sourceMeta.has_audio) {
      checkAudio.disabled = false;
      checkAudio.checked = true;
      audioHint.textContent = !sourceFile
        ? t("audio_hint_ai", { codec: sourceMeta.audio_codec })
        : t("audio_hint_source", { codec: sourceMeta.audio_codec });
    } else {
      checkAudio.disabled = true;
      checkAudio.checked = false;
      audioHint.textContent = !sourceFile
        ? t("audio_hint_none_standalone")
        : t("audio_hint_none_source");
    }
  }

  selectCodec.addEventListener("change", () => updateAudioControl(lastSourceMeta));

  async function collectDroppedFiles(dataTransfer) {
    if (!dataTransfer) return [];
    const items = dataTransfer.items ? Array.from(dataTransfer.items) : [];
    const entries = items
      .map((it) => (typeof it.webkitGetAsEntry === "function" ? it.webkitGetAsEntry() : null))
      .filter(Boolean);

    if (!entries.length) {
      return dataTransfer.files ? Array.from(dataTransfer.files) : [];
    }

    const collected = [];
    async function walkEntry(entry) {
      if (entry.isFile) {
        const file = await new Promise((resolve, reject) => entry.file(resolve, reject));
        collected.push(file);
      } else if (entry.isDirectory) {
        const reader = entry.createReader();
        while (true) {
          const batch = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
          if (!batch.length) break;
          for (const child of batch) {
            await walkEntry(child);
          }
        }
      }
    }

    for (const entry of entries) {
      await walkEntry(entry);
    }
    return collected;
  }

  function bindDropzone(zone, input, onFiles) {
    input.addEventListener("change", () => {
      if (input.files && input.files.length > 0) onFiles(Array.from(input.files));
    });

    ["dragenter", "dragover"].forEach((evt) => {
      zone.addEventListener(evt, (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
      });
    });

    ["dragleave", "drop"].forEach((evt) => {
      zone.addEventListener(evt, (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
      });
    });

    zone.addEventListener("drop", async (e) => {
      const files = await collectDroppedFiles(e.dataTransfer);
      if (files.length > 0) onFiles(files);
    });
  }

  async function applyFpsUpdate() {
    if (!currentJobId) return;
    try {
      const res = await fetch(`/api/update-fps/${currentJobId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target_fps: sourceFile ? null : selectTargetFps.value,
          source_fps: aiIsSequence ? selectSourceFps.value : null,
        }),
      });
      if (!res.ok) return;
      const data = await res.json();
      renderAnalysis(data);
    } catch (_) {
      // /api/process also sends current FPS overrides.
    }
  }

  selectTargetFps.addEventListener("change", () => {
    if (currentJobId && !sourceFile) applyFpsUpdate();
  });

  selectSourceFps.addEventListener("change", () => {
    if (currentJobId && aiIsSequence) applyFpsUpdate();
  });

  bindDropzone(dropSource, inputSource, (files) => {
    sourceFile = files[0];
    nameSource.textContent = sourceFile.name;
    dropSource.classList.add("ready");
    updateAnalyzeReady();
    if (aiFiles.length > 0) runAnalyze();
  });

  bindDropzone(dropAi, inputAi, (files) => {
    aiFiles = files;
    aiIsSequence = detectSequence(files);
    if (files.length === 1) {
      nameAi.textContent = files[0].name;
    } else {
      nameAi.textContent = t("images_selected", { count: files.length, first: files[0].name });
    }
    if (aiIsSequence) {
      selectCodec.value = "png_seq";
    }
    dropAi.classList.add("ready");
    updateAnalyzeReady();
    runAnalyze();
  });

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
  }

  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  async function runAnalyze({ silent = false } = {}) {
    if (aiFiles.length === 0) return null;

    if (eventSource) {
      eventSource.close();
      eventSource = null;
    }

    if (currentJobId) {
      fetch(`/api/cleanup/${currentJobId}`, { method: "DELETE" }).catch(() => {});
      currentJobId = null;
    }

    btnAnalyze.disabled = true;
    analyzeStatus.textContent = t("status_analyzing");
    if (!silent) {
      panelAnalysis.classList.add("hidden");
      panelOptions.classList.add("hidden");
      panelProgress.classList.add("hidden");
    }
    resultBox.classList.add("hidden");
    btnDownload.disabled = false;
    clearError();

    const form = new FormData();
    if (sourceFile) {
      form.append("source_file", sourceFile);
    } else {
      form.append("target_fps", selectTargetFps.value);
    }
    if (aiIsSequence) {
      form.append("source_fps", selectSourceFps.value);
    }
    if (aiFiles.length === 1) {
      form.append("ai_file", aiFiles[0]);
    } else {
      aiFiles.forEach((f) => form.append("ai_files", f));
    }

    try {
      const res = await fetch("/api/analyze", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || t("err_analyze"));

      currentJobId = data.job_id;
      renderAnalysis(data);
      analyzeStatus.textContent = t("status_analyzed");
      return currentJobId;
    } catch (err) {
      analyzeStatus.textContent = t("status_error", { message: err.message });
      showError(err.message);
      return null;
    } finally {
      updateAnalyzeReady();
    }
  }

  function renderAnalysis(data) {
    lastAnalysisData = data;
    const { source, ai, sync_plan, standalone } = data;

    document.getElementById("meta-src-name").textContent = standalone
      ? t("virtual_target_name", { fps: sync_plan.target_fps })
      : source.filename;
    document.getElementById("meta-src-summary").textContent =
      `${source.fps_label} fps | ${source.nb_frames} frames | ${source.duration.toFixed(2)}s`;
    document.getElementById("meta-src-res").textContent = `${source.width}×${source.height}`;
    document.getElementById("meta-src-vcodec").textContent = source.video_codec;
    document.getElementById("meta-src-audio").textContent = source.has_audio
      ? t("audio_yes", { codec: source.audio_codec })
      : t("audio_none");

    document.getElementById("meta-ai-name").textContent = ai.filename;
    document.getElementById("meta-ai-summary").textContent =
      `${ai.fps_label} fps | ${ai.nb_frames} frames | ${ai.duration.toFixed(2)}s`;
    document.getElementById("meta-ai-res").textContent = `${ai.width}×${ai.height}`;
    document.getElementById("meta-ai-vcodec").textContent = ai.video_codec;
    document.getElementById("meta-ai-audio").textContent = ai.has_audio
      ? t("audio_yes", { codec: ai.audio_codec })
      : t("audio_none");

    document.getElementById("sync-pts").textContent = `×${sync_plan.pts_factor}`;
    const driftSign = sync_plan.duration_drift_ms >= 0 ? "+" : "";
    document.getElementById("sync-drift").textContent = `${driftSign}${sync_plan.duration_drift_ms} ms`;
    const deltaSign = sync_plan.frame_delta >= 0 ? "+" : "";
    document.getElementById("sync-delta").textContent = `${deltaSign}${sync_plan.frame_delta} fr`;
    document.getElementById("sync-target").textContent =
      `${sync_plan.target_fps} fps / ${sync_plan.target_frames} fr`;

    lastSourceMeta = source;
    updateAudioControl(source);

    panelAnalysis.classList.remove("hidden");
    panelOptions.classList.remove("hidden");
  }

  function renderOutputVerify(m) {
    resultVerify.textContent = t("result_verify", {
      fps: m.fps_label,
      frames: m.nb_frames,
      duration: m.duration.toFixed(2),
      res: `${m.width}×${m.height}`,
      audio: m.has_audio ? m.audio_codec : t("result_audio_none"),
    });
  }

  btnAnalyze.addEventListener("click", () => runAnalyze());

  btnProcess.addEventListener("click", async () => {
    btnProcess.disabled = true;
    btnAnalyze.disabled = true;
    panelProgress.classList.remove("hidden");
    resultBox.classList.add("hidden");
    btnDownload.disabled = false;
    clearError();

    if (!currentJobId) {
      if (aiFiles.length === 0) {
        showError(t("err_no_ai"));
        btnProcess.disabled = false;
        updateAnalyzeReady();
        return;
      }
      progressLabel.textContent = t("progress_reanalyze");
      const newId = await runAnalyze({ silent: true });
      if (!newId) {
        btnProcess.disabled = false;
        updateAnalyzeReady();
        return;
      }
    }

    progressLabel.textContent = t("progress_running");
    progressPercent.textContent = "0%";
    progressBar.style.width = "0%";
    statFrames.textContent = "0 / 0";
    statFps.textContent = "0 fps";
    statSpeed.textContent = "—";
    statEta.textContent = "—";

    try {
      const processBody = {
        quality: selectQuality.value,
        codec: selectCodec.value,
        remux_audio: checkAudio.checked && !checkAudio.disabled,
        target_fps: sourceFile ? null : selectTargetFps.value,
        source_fps: aiIsSequence ? selectSourceFps.value : null,
      };
      const res = await fetch(`/api/process/${currentJobId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(processBody),
      });
      if (res.status === 404 && aiFiles.length > 0) {
        progressLabel.textContent = t("progress_expired");
        const newId = await runAnalyze({ silent: true });
        if (!newId) throw new Error(t("err_reanalyze"));
        const retryRes = await fetch(`/api/process/${newId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(processBody),
        });
        const retryData = await retryRes.json();
        if (!retryRes.ok) throw new Error(retryData.detail || t("err_start_process"));
        listenProgress(newId);
        return;
      }
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || t("err_start_process"));

      listenProgress(currentJobId);
    } catch (err) {
      showError(err.message);
      btnProcess.disabled = false;
      updateAnalyzeReady();
    }
  });

  function listenProgress(jobId) {
    if (eventSource) eventSource.close();
    eventSource = new EventSource(`/api/progress/${jobId}`);

    eventSource.onmessage = (evt) => {
      const data = JSON.parse(evt.data);
      const p = data.progress || {};

      progressPercent.textContent = `${p.percent ?? 0}%`;
      progressBar.style.width = `${p.percent ?? 0}%`;
      statFrames.textContent = `${p.frame ?? 0} / ${p.total_frames ?? 0}`;
      statFps.textContent = `${p.fps ?? 0} fps`;
      statSpeed.textContent = p.speed || "—";
      statEta.textContent = formatEta(p.eta_seconds);

      if (data.status === "completed") {
        eventSource.close();
        eventSource = null;
        progressLabel.textContent = t("progress_done");
        btnProcess.disabled = false;
        updateAnalyzeReady();

        resultFilename.textContent = data.output_filename || "output.mp4";
        if (data.output_meta) {
          lastOutputMeta = data.output_meta;
          renderOutputVerify(data.output_meta);
        }
        resultBox.classList.remove("hidden");
      } else if (data.status === "error" || data.status === "cancelled") {
        eventSource.close();
        eventSource = null;
        progressLabel.textContent = t("progress_failed");
        showError(data.error || t("err_unknown"));
        btnProcess.disabled = false;
        updateAnalyzeReady();
      }
    };

    eventSource.onerror = () => {
      if (eventSource) {
        eventSource.close();
        eventSource = null;
      }
      btnProcess.disabled = false;
      updateAnalyzeReady();
    };
  }

  btnDownload.addEventListener("click", () => {
    if (!currentJobId) {
      showError(t("err_file_missing"));
      return;
    }
    window.location.href = `/api/download/${currentJobId}?auto_cleanup=false`;
    analyzeStatus.textContent = t("status_downloaded");
  });

  function resetPanelsAfterCleanup(message) {
    if (eventSource) {
      eventSource.close();
      eventSource = null;
    }
    currentJobId = null;
    lastAnalysisData = null;
    lastSourceMeta = null;
    lastOutputMeta = null;
    panelAnalysis.classList.add("hidden");
    panelOptions.classList.add("hidden");
    panelProgress.classList.add("hidden");
    resultBox.classList.add("hidden");
    clearError();
    btnProcess.disabled = false;
    btnDownload.disabled = false;
    updateAnalyzeReady();
    analyzeStatus.textContent = message;
  }

  btnCleanupJob.addEventListener("click", async () => {
    const jobId = currentJobId;
    if (!jobId) {
      resetPanelsAfterCleanup(t("status_no_temp"));
      return;
    }
    try {
      const res = await fetch(`/api/cleanup/${jobId}`, { method: "DELETE" });
      const data = await res.json();
      resetPanelsAfterCleanup(
        data.cleaned ? t("status_temp_deleted") : t("status_temp_none_left")
      );
    } catch (err) {
      showError(t("err_cleanup", { message: err.message }));
    }
  });

  btnCleanupAll.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/cleanup-all", { method: "POST" });
      const data = await res.json();
      resetPanelsAfterCleanup(t("status_cleanup_all", { count: data.cleaned_count }));
    } catch (err) {
      showError(t("err_cleanup", { message: err.message }));
    }
  });
})();
