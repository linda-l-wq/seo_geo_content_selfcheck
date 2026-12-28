<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <link href="https://cdn.jsdelivr.net/npm/quill@1.3.7/dist/quill.snow.css" rel="stylesheet">
  <style>
    body { margin: 0; font-family: sans-serif; background: #fff; }
    .wrap { border-radius: 6px; overflow: hidden; }
    .actions {
      margin-top: 8px;
      display: flex;
      gap: 8px;
      align-items: center;
    }
    button {
      padding: 6px 12px;
      border: 1px solid #ccc;
      border-radius: 6px;
      background: #f6f6f6;
      cursor: pointer;
      font-size: 13px;
    }
    button:hover { background: #ececec; }
    .hint { font-size: 12px; color: #555; }
  </style>
</head>
<body>
  <div class="wrap">
    <div id="toolbar">
      <select class="ql-header">
        <option value="1">H1</option>
        <option value="2">H2</option>
        <option value="3">H3</option>
        <option selected>Normal</option>
      </select>
      <button class="ql-bold"></button>
      <button class="ql-italic"></button>
      <button class="ql-link"></button>
      <button class="ql-list" value="bullet"></button>
      <button class="ql-clean"></button>
    </div>
    <div id="editor" style="height: 220px; font-size: 15px;"></div>
  </div>
  <div class="actions">
    <button type="button" id="sync-btn">Inhalt für Prüfung übernehmen</button>
    <span class="hint" id="status"></span>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/quill@1.3.7/dist/quill.min.js"></script>
  <script>
    function sendMessageToStreamlit(type, data) {
      window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*");
    }

    function setComponentValue(value) {
      sendMessageToStreamlit("streamlit:setComponentValue", { value: value, dataType: "json" });
    }

    function setFrameHeight(height) {
      sendMessageToStreamlit("streamlit:setFrameHeight", { height: height });
    }

    const quill = new Quill("#editor", {
      modules: { toolbar: "#toolbar" },
      theme: "snow"
    });

    let initialized = false;
    window.addEventListener("message", function (event) {
      const msg = event.data;
      if (!msg || msg.type !== "streamlit:render") return;
      const args = msg.args || {};
      if (!initialized && typeof args.initial_html === "string" && args.initial_html.trim()) {
        quill.root.innerHTML = args.initial_html;
        initialized = true;
      }
      setFrameHeight(document.body.scrollHeight + 12);
    });

    document.getElementById("sync-btn").addEventListener("click", function () {
      const text = quill.getText().trim();
      const html = text ? quill.root.innerHTML.trim() : "";
      setComponentValue(html);
      document.getElementById("status").textContent = text ? "Übernommen." : "Editor ist leer.";
      setFrameHeight(document.body.scrollHeight + 12);
    });

    sendMessageToStreamlit("streamlit:componentReady", { apiVersion: 1 });
    setFrameHeight(320);
  </script>
</body>
</html>
