(function () {
  "use strict";

  const video = document.querySelector("#live-video");
  const placeholder = document.querySelector("#video-placeholder");
  const statusMessage = document.querySelector("#status-message");
  const statusDetail = document.querySelector("#status-detail");
  const statusLabel = document.querySelector("#status-label");
  const statusHelp = document.querySelector("#status-help");
  const streamState = document.querySelector("#stream-state");
  const connectionBadge = document.querySelector("#connection-badge");
  const retryButton = document.querySelector("#retry-button");
  const backToLiveButton = document.querySelector("#back-to-live");
  const channelCards = document.querySelectorAll("[data-channel-card]");
  const playerEyebrow = document.querySelector("#player-eyebrow");
  const playerHeading = document.querySelector("#player-heading");
  const sourceLabel = document.querySelector("#source-label");
  const hlsEndpoint = document.querySelector("#hls-endpoint");
  const qualitySelect = document.querySelector("#quality-select");
  const levelLabel = document.querySelector("#level-label");
  const statBandwidth = document.querySelector("#stat-bandwidth");
  const statLatency = document.querySelector("#stat-latency");
  const statSwitches = document.querySelector("#stat-switches");
  const statBuffer = document.querySelector("#stat-buffer");
  const vodSection = document.querySelector("#vod-section");
  const vodList = document.querySelector("#vod-list");
  const vodEmpty = document.querySelector("#vod-empty");
  const vodRefreshButton = document.querySelector("#vod-refresh");
  const liveUrl = video?.dataset.hlsUrl?.trim();
  const vodApiUrl = vodSection?.dataset.vodApiUrl?.trim();
  const vodBaseUrl = vodSection?.dataset.vodBaseUrl?.trim();
  const channelName = playerHeading?.dataset.channelName || "";
  const liveSourceLabel = sourceLabel?.textContent || "";
  const vodEmptyText = vodEmpty?.textContent || "";
  const retryDelays = [1000, 2000, 5000];
  const decimal = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

  let hls = null;
  let retryTimer = null;
  let retryCount = 0;
  let mode = "live"; // "live": phiên đang phát, "vod": bản ghi đã lưu
  let currentUrl = liveUrl;
  let currentVod = "";
  let levelSwitches = -1; // lần LEVEL_SWITCHED đầu tiên là chọn mức ban đầu, không tính

  async function refreshChannelStates() {
    await Promise.all(Array.from(channelCards, async (card) => {
      const status = card.querySelector("[data-channel-status]");
      try {
        const response = await fetch(card.dataset.hlsUrl, { cache: "no-store" });
        const isLive = response.ok;
        status.dataset.state = isLive ? "live" : "offline";
        status.textContent = isLive ? "Live" : "Offline";
      } catch (_error) {
        status.dataset.state = "offline";
        status.textContent = "Offline";
      }
    }));
  }

  function setState(state, label, help, detail) {
    connectionBadge.dataset.state = state;
    connectionBadge.textContent = label;
    streamState.textContent = label;
    statusLabel.textContent = label;
    statusHelp.textContent = help;
    statusMessage.textContent = label;
    statusDetail.textContent = detail;
    document.querySelector(".status-indicator").dataset.state = state;

    const showPlaceholder = !["live", "ready"].includes(state);
    placeholder.classList.toggle("is-hidden", !showPlaceholder);
    retryButton.hidden = !["offline", "error"].includes(state);
  }

  function setPlaying(detail) {
    if (mode === "vod") {
      setState("live", "Đang phát bản ghi", "Có thể tua tới bất kỳ đoạn nào của phiên đã lưu.", detail);
    } else {
      setState("live", "Đang phát trực tiếp", "Hình ảnh và âm thanh đang được truyền.", detail);
    }
  }

  function formatSeconds(seconds) {
    return `${decimal.format(seconds)} s`;
  }

  function formatMbps(bitsPerSecond) {
    return `${decimal.format(bitsPerSecond / 1e6)} Mbit/s`;
  }

  function levelName(level) {
    return level.height ? `${level.height}p` : `${Math.round(level.bitrate / 1000)} kbps`;
  }

  function resetQualityUi(message) {
    qualitySelect.replaceChildren(new Option("Tự động (ABR)", "-1"));
    qualitySelect.disabled = true;
    levelLabel.textContent = message;
  }

  function populateQualityOptions() {
    const options = hls.levels
      .map((level, index) => ({ level, index }))
      .sort((a, b) => b.level.bitrate - a.level.bitrate)
      .map(({ level, index }) => new Option(`${levelName(level)} · ${formatMbps(level.bitrate)}`, String(index)));
    qualitySelect.replaceChildren(new Option("Tự động (ABR)", "-1"), ...options);
    qualitySelect.value = "-1";
    qualitySelect.disabled = hls.levels.length < 2;
    levelLabel.textContent = `Playlist có ${hls.levels.length} mức, đang chọn mức đầu tiên...`;
  }

  function updateLevelLabel() {
    const level = hls?.levels[hls.currentLevel];
    if (!level) return;
    const how = hls.autoLevelEnabled ? "tự động" : "chọn tay";
    levelLabel.textContent = `Đang phát ${levelName(level)} · ${formatMbps(level.bitrate)} (${how})`;
  }

  function bufferAhead() {
    const time = video.currentTime;
    for (let i = 0; i < video.buffered.length; i += 1) {
      if (video.buffered.start(i) <= time + 0.1 && time <= video.buffered.end(i)) {
        return video.buffered.end(i) - time;
      }
    }
    return 0;
  }

  function updateStats() {
    statBuffer.textContent = video.readyState > 0 ? formatSeconds(bufferAhead()) : "—";
    if (!hls || !hls.levels?.length) {
      statBandwidth.textContent = "—";
      statLatency.textContent = "—";
      statSwitches.textContent = "—";
      return;
    }
    const bandwidth = hls.bandwidthEstimate;
    statBandwidth.textContent = Number.isFinite(bandwidth) && bandwidth > 0 ? formatMbps(bandwidth) : "—";
    // hls.latency: khoảng cách từ vị trí đang phát tới điểm live mới nhất của playlist.
    const latency = hls.latency;
    statLatency.textContent = mode === "live" && Number.isFinite(latency) && latency > 0 ? formatSeconds(latency) : "—";
    statSwitches.textContent = String(Math.max(levelSwitches, 0));
  }

  function destroyPlayer() {
    if (retryTimer) {
      window.clearTimeout(retryTimer);
      retryTimer = null;
    }
    if (hls) {
      hls.destroy();
      hls = null;
    }
    video.removeAttribute("src");
    video.load();
    resetQualityUi("Chưa có mức nào");
  }

  function scheduleRetry(reason) {
    if (retryTimer || retryCount >= retryDelays.length) {
      if (mode === "vod") {
        setState("offline", "Không tải được bản ghi", "Bản ghi có thể đã bị xóa khỏi web server.", reason);
      } else {
        setState("offline", "Nguồn chưa sẵn sàng", "Bật OBS/FFmpeg rồi thử lại.", reason);
      }
      return;
    }

    const delay = retryDelays[retryCount];
    retryCount += 1;
    setState("retrying", "Đang thử kết nối lại", `Lần thử ${retryCount}/${retryDelays.length}...`, reason);
    retryTimer = window.setTimeout(() => {
      retryTimer = null;
      startPlayer();
    }, delay);
  }

  function handleFatalHlsError(data) {
    if (data.type === Hls.ErrorTypes.NETWORK_ERROR) {
      scheduleRetry("Không tải được playlist hoặc segment HLS.");
      return;
    }
    if (data.type === Hls.ErrorTypes.MEDIA_ERROR && hls) {
      setState("loading", "Đang khôi phục media", "Đang sửa lỗi giải mã video...", "HLS gặp lỗi media tạm thời.");
      hls.recoverMediaError();
      return;
    }
    scheduleRetry("Trình phát gặp lỗi không thể tự khôi phục.");
  }

  function attachVideoEvents() {
    video.addEventListener("playing", () => {
      retryCount = 0;
      setPlaying("Kết nối HLS hoạt động bình thường.");
    });
    video.addEventListener("canplay", () => {
      if (video.paused) {
        setState("ready", "Sẵn sàng phát", "Bấm Play trên trình phát để bắt đầu.", "Đã nhận playlist và dữ liệu video từ web server HLS.");
      }
    });
    video.addEventListener("waiting", () => {
      if (!video.paused) {
        setState("waiting", "Đang đệm video", "Đang chờ segment HLS tiếp theo...", "Kết nối vẫn còn nhưng buffer đang thấp.");
      }
    });
    video.addEventListener("stalled", () => {
      if (mode === "live" && !video.paused) scheduleRetry("Dữ liệu video bị gián đoạn.");
    });
    video.addEventListener("ended", () => {
      if (mode === "vod") {
        setState("ended", "Đã xem hết bản ghi", "Chọn bản ghi khác hoặc quay lại trực tiếp.", "Đã phát tới #EXT-X-ENDLIST của playlist VOD.");
        return;
      }
      setState("ended", "Phiên phát đã kết thúc", "Phiên vừa phát sẽ có trong mục Xem lại sau ít giây.", "Playlist live đã có #EXT-X-ENDLIST.");
      retryButton.hidden = false;
      window.setTimeout(refreshVodList, 12000);
    });
    video.addEventListener("error", () => {
      scheduleRetry("Không thể phát nguồn HLS trong trình duyệt này.");
    });
  }

  function startNativePlayer() {
    resetQualityUi("Trình duyệt tự chọn mức (HLS native)");
    setState("loading", "Đang kết nối", "Đang tải HLS bằng trình phát tích hợp của trình duyệt.", "Đang tải playlist...");
    video.src = currentUrl;
    video.load();
    video.play().catch(() => {
      // Autoplay with audio is commonly blocked; native controls remain available.
    });
  }

  function startHlsJsPlayer() {
    levelSwitches = -1;
    hls = new Hls({
      enableWorker: true,
      lowLatencyMode: false,
      backBufferLength: 30,
    });
    hls.on(Hls.Events.MANIFEST_LOADING, () => {
      setState("loading", "Đang kết nối", "Đang tải playlist HLS...", "Web server Nginx đang trả master playlist.");
    });
    hls.on(Hls.Events.MANIFEST_PARSED, () => {
      populateQualityOptions();
      setState("ready", "Sẵn sàng phát", "Bấm Play nếu trình duyệt chặn tự động phát.", "Playlist đã được tải thành công.");
      video.play().catch(() => {
        // Autoplay with audio is commonly blocked; native controls remain available.
      });
    });
    hls.on(Hls.Events.LEVEL_SWITCHED, () => {
      levelSwitches += 1;
      updateLevelLabel();
    });
    hls.on(Hls.Events.FRAG_BUFFERED, () => {
      if (!video.paused) setPlaying("Đang nhận segment HLS.");
    });
    hls.on(Hls.Events.ERROR, (_event, data) => {
      if (data.fatal) handleFatalHlsError(data);
    });
    hls.loadSource(currentUrl);
    hls.attachMedia(video);
  }

  function startPlayer() {
    destroyPlayer();
    if (!currentUrl) {
      setState("error", "Thiếu URL HLS", "Kiểm tra biến môi trường HLS_BASE_URL.", "Flask chưa nhận được địa chỉ playlist.");
      return;
    }
    // hls.js trước để đọc được các mức chất lượng; HLS native (Safari cũ) là phương án dự phòng.
    if (window.Hls && Hls.isSupported()) {
      startHlsJsPlayer();
    } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
      startNativePlayer();
    } else {
      setState("error", "Trình duyệt không hỗ trợ", "Hãy thử Chrome, Edge, Firefox hoặc Safari mới.", "Không tìm thấy HLS native hay hls.js.");
    }
  }

  function sessionLabel(name) {
    const match = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z/.exec(name);
    if (!match) return name;
    const [year, month, day, hour, minute, second] = match.slice(1).map(Number);
    return new Date(Date.UTC(year, month - 1, day, hour, minute, second)).toLocaleString("vi-VN");
  }

  function showSource() {
    const isVod = mode === "vod";
    playerEyebrow.textContent = isVod ? "ĐANG XEM LẠI (VOD)" : "ĐANG XEM TRỰC TIẾP";
    playerHeading.textContent = isVod ? `${channelName} · ${sessionLabel(currentVod)}` : channelName;
    sourceLabel.textContent = isVod ? "Bản ghi HLS đã lưu · playlist VOD có #EXT-X-ENDLIST" : liveSourceLabel;
    hlsEndpoint.textContent = currentUrl || "Chưa cấu hình";
    backToLiveButton.hidden = !isVod;
    vodList.querySelectorAll(".vod-item").forEach((button) => {
      button.classList.toggle("is-selected", isVod && button.dataset.vodName === currentVod);
    });
  }

  function renderVodList(sessions) {
    const basePath = vodBaseUrl ? new URL(vodBaseUrl, window.location.href).pathname : "";
    const items = sessions.map((name) => {
      const item = document.createElement("li");
      const button = document.createElement("button");
      const title = document.createElement("strong");
      const path = document.createElement("span");
      button.type = "button";
      button.className = "vod-item";
      button.dataset.vodName = name;
      button.classList.toggle("is-selected", mode === "vod" && name === currentVod);
      title.textContent = sessionLabel(name);
      path.textContent = `${basePath}${name}/master.m3u8`;
      button.append(title, path);
      item.append(button);
      return item;
    });
    vodList.replaceChildren(...items);
    vodEmpty.textContent = vodEmptyText;
    vodEmpty.hidden = sessions.length > 0;
  }

  async function refreshVodList() {
    if (!vodApiUrl) return;
    try {
      const response = await fetch(vodApiUrl, { cache: "no-store" });
      let sessions = [];
      if (response.ok) {
        const entries = await response.json();
        sessions = entries
          .filter((entry) => entry.type === "directory")
          .map((entry) => entry.name)
          .sort()
          .reverse();
      } else if (response.status !== 404) {
        throw new Error(`HTTP ${response.status}`);
      }
      renderVodList(sessions);
    } catch (_error) {
      vodEmpty.hidden = false;
      vodEmpty.textContent = "Không đọc được danh sách bản ghi từ web server HLS.";
    }
  }

  function playVod(name) {
    mode = "vod";
    currentVod = name;
    currentUrl = `${vodBaseUrl}${encodeURIComponent(name)}/master.m3u8`;
    retryCount = 0;
    showSource();
    startPlayer();
  }

  function backToLive() {
    mode = "live";
    currentVod = "";
    currentUrl = liveUrl;
    retryCount = 0;
    showSource();
    startPlayer();
  }

  retryButton.addEventListener("click", () => {
    retryCount = 0;
    startPlayer();
  });
  backToLiveButton.addEventListener("click", backToLive);
  vodRefreshButton.addEventListener("click", refreshVodList);
  vodList.addEventListener("click", (event) => {
    const button = event.target.closest(".vod-item");
    if (button) playVod(button.dataset.vodName);
  });
  qualitySelect.addEventListener("change", () => {
    if (!hls) return;
    const level = Number(qualitySelect.value);
    // nextLevel đổi mức ở segment kế tiếp mà không xóa buffer đang phát; -1 = tự động.
    hls.nextLevel = level;
    if (level === -1 || level === hls.currentLevel) {
      updateLevelLabel();
    } else {
      levelLabel.textContent = `Đang chuyển sang ${levelName(hls.levels[level])} ở segment kế tiếp...`;
    }
  });

  attachVideoEvents();
  showSource();
  setState("idle", "Đang khởi tạo", "Đang chuẩn bị trình phát...", "Kiểm tra khả năng phát HLS của trình duyệt.");
  refreshChannelStates();
  refreshVodList();
  window.setInterval(refreshChannelStates, 10000);
  window.setInterval(refreshVodList, 15000);
  window.setInterval(updateStats, 1000);
  startPlayer();
}());
