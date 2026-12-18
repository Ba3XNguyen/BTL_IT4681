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
  const channelCards = document.querySelectorAll("[data-channel-card]");
  const hlsUrl = video?.dataset.hlsUrl?.trim();
  const retryDelays = [1000, 2000, 5000];

  let hls = null;
  let retryTimer = null;
  let retryCount = 0;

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
  }

  function scheduleRetry(reason) {
    if (retryTimer || retryCount >= retryDelays.length) {
      setState("offline", "Nguồn chưa sẵn sàng", "Bật OBS/FFmpeg rồi thử lại.", reason);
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
      setState("live", "Đang phát trực tiếp", "Hình ảnh và âm thanh đang được truyền.", "Kết nối HLS hoạt động bình thường.");
    });
    video.addEventListener("canplay", () => {
      if (video.paused) {
        setState("ready", "Sẵn sàng phát", "Bấm Play trên trình phát để bắt đầu.", "Đã nhận playlist và dữ liệu video từ MediaMTX.");
      }
    });
    video.addEventListener("waiting", () => {
      if (!video.paused) {
        setState("waiting", "Đang đệm video", "Đang chờ segment HLS tiếp theo...", "Kết nối vẫn còn nhưng buffer đang thấp.");
      }
    });
    video.addEventListener("stalled", () => {
      if (!video.paused) scheduleRetry("Dữ liệu video bị gián đoạn.");
    });
    video.addEventListener("error", () => {
      scheduleRetry("Không thể phát nguồn HLS trong trình duyệt này.");
    });
  }

  function startNativePlayer() {
    setState("loading", "Đang kết nối", "Đang tải HLS bằng trình phát tích hợp của trình duyệt.", "Đang tải playlist livestream...");
    video.src = hlsUrl;
    video.load();
    video.play().catch(() => {
      // Autoplay with audio is commonly blocked; native controls remain available.
    });
  }

  function startHlsJsPlayer() {
    hls = new Hls({
      enableWorker: true,
      lowLatencyMode: false,
      backBufferLength: 30,
    });
    hls.on(Hls.Events.MANIFEST_LOADING, () => {
      setState("loading", "Đang kết nối", "Đang tải playlist HLS...", "MediaMTX đang cung cấp manifest.");
    });
    hls.on(Hls.Events.MANIFEST_PARSED, () => {
      setState("ready", "Sẵn sàng phát", "Bấm Play nếu trình duyệt chặn tự động phát.", "Playlist đã được tải thành công.");
      video.play().catch(() => {
        // Autoplay with audio is commonly blocked; native controls remain available.
      });
    });
    hls.on(Hls.Events.FRAG_BUFFERED, () => {
      if (!video.paused) setState("live", "Đang phát trực tiếp", "Hình ảnh và âm thanh đang được truyền.", "Đang nhận segment HLS.");
    });
    hls.on(Hls.Events.ERROR, (_event, data) => {
      if (data.fatal) handleFatalHlsError(data);
    });
    hls.loadSource(hlsUrl);
    hls.attachMedia(video);
  }

  function startPlayer() {
    destroyPlayer();
    if (!hlsUrl) {
      setState("error", "Thiếu URL HLS", "Kiểm tra biến môi trường HLS_BASE_URL.", "Flask chưa nhận được địa chỉ playlist.");
      return;
    }
    if (video.canPlayType("application/vnd.apple.mpegurl")) {
      startNativePlayer();
    } else if (window.Hls && Hls.isSupported()) {
      startHlsJsPlayer();
    } else {
      setState("error", "Trình duyệt không hỗ trợ", "Hãy thử Chrome, Edge, Firefox hoặc Safari mới.", "Không tìm thấy HLS native hay hls.js.");
    }
  }

  retryButton.addEventListener("click", () => {
    retryCount = 0;
    startPlayer();
  });
  attachVideoEvents();
  setState("idle", "Đang khởi tạo", "Đang chuẩn bị trình phát...", "Kiểm tra khả năng phát HLS của trình duyệt.");
  refreshChannelStates();
  window.setInterval(refreshChannelStates, 10000);
  startPlayer();
}());
