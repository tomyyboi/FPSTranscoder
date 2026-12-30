(() => {
  const TRANSLATIONS = {
    en: {
      page_title: "FPS Transcoder — AI Rush Resync",
      subtitle: "Frame-accurate resynchronization via Optical Flow / RIFE",
      ffmpeg_ok: "FFmpeg OK",
      rife_ok: "RIFE OK",
      rife_missing: "RIFE missing",
      rife_missing_title: "Optional: place rife-ncnn-vulkan in tools/rife-ncnn-vulkan/",
      cleanup_all: "Clean temp files",

      step1_title: "Input media",
      drop_source_label: "SOURCE CLIP (Reference — optional)",
      drop_source_hint: "Drag & drop or leave empty for a simple FPS conversion",
      drop_source_empty: "No file selected (standalone mode)",
      drop_ai_label: "AI CLIP or IMAGE SEQUENCE",
      drop_ai_hint: "Single video, multiple images, folder or .zip archive",
      drop_ai_empty: "No file selected",
      images_selected: "{count} images selected ({first} …)",

      source_fps_label: "Source FPS (sequence)",
      target_fps_label: "Target FPS (no source)",
      btn_analyze: "Analyze with ffprobe",

      step2_title: "ffprobe Analysis & Sync Plan",
      meta_source_title: "SOURCE",
      pill_reference: "Reference",
      meta_ai_title: "AI CLIP",
      pill_input: "Input",
      virtual_target_name: "Virtual target — {fps} fps (no Source Clip)",
      dt_resolution: "Resolution",
      dt_video_codec: "Video codec",
      dt_audio_track: "Audio track",
      audio_yes: "Yes ({codec})",
      audio_none: "None",

      sync_pts: "setpts factor",
      sync_drift: "Duration drift",
      sync_delta: "Frame delta",
      sync_target: "Final target",

      step3_title: "Interpolation & Export Settings",
      label_quality: "Interpolation method / quality",
      label_codec: "Output format",
      codec_h264: "H.264 High Quality (.mp4 — CRF 16, yuv420p)",
      codec_prores: "Apple ProRes 422 HQ (.mov — 10-bit, post-prod)",
      codec_png_seq: "PNG Image Sequence (.zip — lossless)",
      not_installed: "(not installed)",
      preset_blend: "Blend (no warping) — blend / scd=fdiff (natural motion blur)",
      preset_fast: "Fast — mci / obmc / epzs / mb16 / scd",
      preset_balanced: "Balanced — mci / aobmc / umh / mb16 / sp32 / vsbmc / scd",
      preset_high: "High quality (mb16) — mci / aobmc / esa / mb16 / sp64 / vsbmc / scd",
      preset_rife: "Lightweight AI (RIFE Vulkan) — rife-ncnn-vulkan (GPU, no PyTorch/CUDA)",

      audio_remux_source: "Automatically remux Source Clip audio into final file",
      audio_keep_ai: "Keep AI Clip audio track in final file",
      audio_hint_png: "(not applicable for PNG image sequence)",
      audio_hint_ai: "(AI track: {codec})",
      audio_hint_source: "(source track: {codec})",
      audio_hint_none_standalone: "(no audio track detected)",
      audio_hint_none_source: "(no audio track detected on Source Clip)",
      btn_process: "Start resynchronization",

      step4_title: "Processing & Export",
      progress_init: "Initializing FFmpeg...",
      progress_running: "Interpolating frames...",
      progress_reanalyze: "Re-analyzing media before processing...",
      progress_expired: "Session expired, re-analyzing...",
      progress_done: "Render completed.",
      progress_failed: "Processing failed.",
      stat_frames_label: "Frames:",
      stat_fps_label: "Rate:",
      stat_speed_label: "Speed:",
      stat_eta_label: "ETA:",

      result_badge: "SYNC VERIFIED",
      result_verify: "Verified output: {fps} fps | {frames} frames | {duration}s | {res} | Audio: {audio}",
      result_audio_none: "none",
      btn_download: "Download final file",
      btn_cleanup_job: "Delete temp files",

      status_analyzing: "Uploading and analyzing with ffprobe...",
      status_analyzed: "Analysis completed.",
      status_error: "Error: {message}",
      status_downloaded: "Download started. You can adjust settings and re-render, or click “Delete temp files”.",
      status_no_temp: "No active temporary files to delete.",
      status_temp_deleted: "Session temporary files deleted.",
      status_temp_none_left: "No remaining temporary files for this session.",
      status_cleanup_all: "Cleanup completed ({count} session(s) removed).",

      err_no_ai: "Please select an AI clip or image sequence.",
      err_analyze: "Error during analysis.",
      err_reanalyze: "Unable to restart analysis.",
      err_start_process: "Unable to start processing.",
      err_unknown: "Unknown error.",
      err_file_missing: "File is no longer available. Please re-run resynchronization.",
      err_cleanup: "Cleanup error: {message}",
    },
    fr: {
      page_title: "FPS Transcoder — Resynchro Rush IA",
      subtitle: "Resynchronisation frame-accurate par Optical Flow / RIFE",
      ffmpeg_ok: "FFmpeg OK",
      rife_ok: "RIFE OK",
      rife_missing: "RIFE absent",
      rife_missing_title: "Optionnel : placer rife-ncnn-vulkan dans tools/rife-ncnn-vulkan/",
      cleanup_all: "Nettoyer les temporaires",

      step1_title: "Rushs en entrée",
      drop_source_label: "RUSH SOURCE (Référence — optionnel)",
      drop_source_hint: "Glisser-déposer ou laisser vide pour un simple changement de FPS",
      drop_source_empty: "Aucun fichier sélectionné (mode autonome)",
      drop_ai_label: "RUSH IA ou SUITE D'IMAGES",
      drop_ai_hint: "Vidéo unique, sélection multiple d'images, dossier ou archive .zip",
      drop_ai_empty: "Aucun fichier sélectionné",
      images_selected: "{count} images sélectionnées ({first} …)",

      source_fps_label: "FPS source (suite)",
      target_fps_label: "FPS cible (sans source)",
      btn_analyze: "Analyser avec ffprobe",

      step2_title: "Analyse ffprobe & Plan de synchronisation",
      meta_source_title: "SOURCE",
      pill_reference: "Référence",
      meta_ai_title: "RUSH IA",
      pill_input: "Entrée",
      virtual_target_name: "Cible virtuelle — {fps} fps (sans Rush Source)",
      dt_resolution: "Résolution",
      dt_video_codec: "Codec vidéo",
      dt_audio_track: "Piste audio",
      audio_yes: "Oui ({codec})",
      audio_none: "Aucune",

      sync_pts: "Facteur setpts",
      sync_drift: "Drift durée",
      sync_delta: "Delta frames",
      sync_target: "Cible finale",

      step3_title: "Paramètres d'interpolation & Export",
      label_quality: "Méthode / Qualité d'interpolation",
      label_codec: "Format de sortie",
      codec_h264: "H.264 High Quality (.mp4 — CRF 16, yuv420p)",
      codec_prores: "Apple ProRes 422 HQ (.mov — 10-bit, post-prod)",
      codec_png_seq: "Suite d'images PNG (.zip — lossless, sans perte)",
      not_installed: "(non installé)",
      preset_blend: "Blend (sans warping) — blend / scd=fdiff (naturel sur le motion blur)",
      preset_fast: "Rapide — mci / obmc / epzs / mb16 / scd",
      preset_balanced: "Équilibré — mci / aobmc / umh / mb16 / sp32 / vsbmc / scd",
      preset_high: "Haute qualité (mb16) — mci / aobmc / esa / mb16 / sp64 / vsbmc / scd",
      preset_rife: "IA Légère (RIFE Vulkan) — rife-ncnn-vulkan (GPU, sans PyTorch/CUDA)",

      audio_remux_source: "Remuxer automatiquement l'audio du Rush Source dans le fichier final",
      audio_keep_ai: "Conserver la piste audio du Rush IA dans le fichier final",
      audio_hint_png: "(non applicable pour une suite d'images PNG)",
      audio_hint_ai: "(piste IA : {codec})",
      audio_hint_source: "(piste source : {codec})",
      audio_hint_none_standalone: "(aucune piste audio détectée)",
      audio_hint_none_source: "(aucune piste audio détectée sur le Rush Source)",
      btn_process: "Lancer la resynchronisation",

      step4_title: "Traitement & Export",
      progress_init: "Initialisation FFmpeg...",
      progress_running: "Interpolation des images en cours...",
      progress_reanalyze: "Nouvelle analyse avant traitement...",
      progress_expired: "Session expirée, ré-analyse en cours...",
      progress_done: "Rendu terminé.",
      progress_failed: "Échec du traitement.",
      stat_frames_label: "Frames :",
      stat_fps_label: "Cadence :",
      stat_speed_label: "Vitesse :",
      stat_eta_label: "ETA :",

      result_badge: "SYNCHRO VALIDÉE",
      result_verify: "Sortie vérifiée : {fps} fps | {frames} frames | {duration}s | {res} | Audio : {audio}",
      result_audio_none: "aucun",
      btn_download: "Télécharger le fichier final",
      btn_cleanup_job: "Supprimer les temporaires",

      status_analyzing: "Upload et analyse ffprobe en cours...",
      status_analyzed: "Analyse terminée.",
      status_error: "Erreur : {message}",
      status_downloaded: "Téléchargement lancé. Vous pouvez ajuster les paramètres et relancer un rendu, ou cliquer sur « Supprimer les temporaires ».",
      status_no_temp: "Aucun fichier temporaire actif à supprimer.",
      status_temp_deleted: "Fichiers temporaires de la session supprimés.",
      status_temp_none_left: "Aucun fichier temporaire restant pour cette session.",
      status_cleanup_all: "Nettoyage effectué ({count} session(s) supprimée(s)).",

      err_no_ai: "Veuillez sélectionner un Rush IA ou une suite d'images.",
      err_analyze: "Erreur lors de l'analyse.",
      err_reanalyze: "Impossible de relancer l'analyse.",
      err_start_process: "Impossible de démarrer le traitement.",
      err_unknown: "Erreur inconnue.",
      err_file_missing: "Le fichier n'est plus disponible. Relancez la resynchronisation.",
      err_cleanup: "Erreur lors du nettoyage : {message}",
    },
    es: {
      page_title: "FPS Transcoder — Resincronización IA",
      subtitle: "Resincronización exacta por Optical Flow / RIFE",
      ffmpeg_ok: "FFmpeg OK",
      rife_ok: "RIFE OK",
      rife_missing: "RIFE ausente",
      rife_missing_title: "Opcional: colocar rife-ncnn-vulkan en tools/rife-ncnn-vulkan/",
      cleanup_all: "Limpiar temporales",

      step1_title: "Archivos de entrada",
      drop_source_label: "CLIP FUENTE (Referencia — opcional)",
      drop_source_hint: "Arrastra y suelta o deja vacío para un cambio simple de FPS",
      drop_source_empty: "Ningún archivo seleccionado (modo autónomo)",
      drop_ai_label: "CLIP IA o SECUENCIA DE IMÁGENES",
      drop_ai_hint: "Vídeo único, varias imágenes, carpeta o archivo .zip",
      drop_ai_empty: "Ningún archivo seleccionado",
      images_selected: "{count} imágenes seleccionadas ({first} …)",

      source_fps_label: "FPS origen (secuencia)",
      target_fps_label: "FPS destino (sin fuente)",
      btn_analyze: "Analizar con ffprobe",

      step2_title: "Análisis ffprobe y plan de sincronización",
      meta_source_title: "FUENTE",
      pill_reference: "Referencia",
      meta_ai_title: "CLIP IA",
      pill_input: "Entrada",
      virtual_target_name: "Destino virtual — {fps} fps (sin Clip Fuente)",
      dt_resolution: "Resolución",
      dt_video_codec: "Códec de vídeo",
      dt_audio_track: "Pista de audio",
      audio_yes: "Sí ({codec})",
      audio_none: "Ninguna",

      sync_pts: "Factor setpts",
      sync_drift: "Desfase duración",
      sync_delta: "Delta frames",
      sync_target: "Destino final",

      step3_title: "Ajustes de interpolación y exportación",
      label_quality: "Método / Calidad de interpolación",
      label_codec: "Formato de salida",
      codec_h264: "H.264 Alta Calidad (.mp4 — CRF 16, yuv420p)",
      codec_prores: "Apple ProRes 422 HQ (.mov — 10-bit, post-prod)",
      codec_png_seq: "Secuencia de imágenes PNG (.zip — sin pérdida)",
      not_installed: "(no instalado)",
      preset_blend: "Blend (sin warping) — blend / scd=fdiff (natural en desenfoque)",
      preset_fast: "Rápido — mci / obmc / epzs / mb16 / scd",
      preset_balanced: "Equilibrado — mci / aobmc / umh / mb16 / sp32 / vsbmc / scd",
      preset_high: "Alta calidad (mb16) — mci / aobmc / esa / mb16 / sp64 / vsbmc / scd",
      preset_rife: "IA Ligera (RIFE Vulkan) — rife-ncnn-vulkan (GPU, sin PyTorch/CUDA)",

      audio_remux_source: "Remultiplexar automáticamente el audio del Clip Fuente en el archivo final",
      audio_keep_ai: "Conservar la pista de audio del Clip IA en el archivo final",
      audio_hint_png: "(no aplicable para secuencia PNG)",
      audio_hint_ai: "(pista IA: {codec})",
      audio_hint_source: "(pista fuente: {codec})",
      audio_hint_none_standalone: "(ninguna pista de audio detectada)",
      audio_hint_none_source: "(ninguna pista de audio detectada en el Clip Fuente)",
      btn_process: "Iniciar resincronización",

      step4_title: "Procesamiento y exportación",
      progress_init: "Inicializando FFmpeg...",
      progress_running: "Interpolando fotogramas...",
      progress_reanalyze: "Reanalizando antes de procesar...",
      progress_expired: "Sesión expirada, reanalizando...",
      progress_done: "Renderizado completado.",
      progress_failed: "Error en el procesamiento.",
      stat_frames_label: "Frames:",
      stat_fps_label: "Tasa:",
      stat_speed_label: "Velocidad:",
      stat_eta_label: "ETA:",

      result_badge: "SINCRONIZACIÓN VERIFICADA",
      result_verify: "Salida verificada: {fps} fps | {frames} frames | {duration}s | {res} | Audio: {audio}",
      result_audio_none: "ninguno",
      btn_download: "Descargar archivo final",
      btn_cleanup_job: "Eliminar temporales",

      status_analyzing: "Subiendo y analizando con ffprobe...",
      status_analyzed: "Análisis completado.",
      status_error: "Error: {message}",
      status_downloaded: "Descarga iniciada. Puedes ajustar parámetros y volver a renderizar, o pulsar «Eliminar temporales».",
      status_no_temp: "No hay archivos temporales activos para eliminar.",
      status_temp_deleted: "Archivos temporales de la sesión eliminados.",
      status_temp_none_left: "No quedan archivos temporales para esta sesión.",
      status_cleanup_all: "Limpieza completada ({count} sesión(es) eliminada(s)).",

      err_no_ai: "Selecciona un clip IA o una secuencia de imágenes.",
      err_analyze: "Error durante el análisis.",
      err_reanalyze: "No se pudo reiniciar el análisis.",
      err_start_process: "No se pudo iniciar el procesamiento.",
      err_unknown: "Error desconocido.",
      err_file_missing: "El archivo ya no está disponible. Vuelve a ejecutar la resincronización.",
      err_cleanup: "Error al limpiar: {message}",
    },
  };

  const STORAGE_KEY = "fps_transcoder_lang";
  let currentLang = localStorage.getItem(STORAGE_KEY) || "en";
  if (!TRANSLATIONS[currentLang]) currentLang = "en";

  function t(key, vars = {}) {
    const dict = TRANSLATIONS[currentLang] || TRANSLATIONS.en;
    let str = dict[key] ?? TRANSLATIONS.en[key] ?? key;
    Object.entries(vars).forEach(([k, v]) => {
      str = str.replaceAll(`{${k}}`, String(v));
    });
    return str;
  }

  function applyStaticTranslations() {
    document.documentElement.lang = currentLang;
    document.title = t("page_title");
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = t(key);
    });
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      const key = el.getAttribute("data-i18n-title");
      if (key) el.title = t(key);
    });
    document.querySelectorAll("#select-quality option").forEach((opt) => {
      const key = `preset_${opt.value}`;
      let label = t(key);
      if (opt.disabled && opt.value === "rife") {
        label += ` ${t("not_installed")}`;
      }
      opt.textContent = label;
    });
  }

  function setLang(lang) {
    if (!TRANSLATIONS[lang]) return;
    currentLang = lang;
    localStorage.setItem(STORAGE_KEY, lang);
    applyStaticTranslations();
    document.dispatchEvent(new CustomEvent("langchange", { detail: { lang } }));
  }

  window.i18n = {
    t,
    setLang,
    getLang: () => currentLang,
    applyStaticTranslations,
  };
})();
