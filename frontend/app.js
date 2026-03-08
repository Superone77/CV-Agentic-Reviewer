(function () {
  const fileInput = document.getElementById("file-input");
  const uploadBtn = document.getElementById("upload-btn");
  const uploadStatus = document.getElementById("upload-status");
  const uploadSection = document.getElementById("upload-section");
  const resultSection = document.getElementById("result-section");

  const summaryText = document.getElementById("summary-text");
  const strengthsList = document.getElementById("strengths-list");
  const weaknessesList = document.getElementById("weaknesses-list");
  const suggestionsList = document.getElementById("suggestions-list");
  const projectsList = document.getElementById("projects-list");
  const workExperiencesList = document.getElementById("work-experiences-list");

  const API_BASE = "";

  function setStatus(msg, type = "") {
    uploadStatus.textContent = msg;
    uploadStatus.className = "status " + type;
  }

  fileInput.addEventListener("change", function () {
    uploadBtn.disabled = !fileInput.files || fileInput.files.length === 0;
    if (uploadBtn.disabled) setStatus("");
    else setStatus("已选择: " + fileInput.files[0].name);
  });

  uploadBtn.addEventListener("click", async function () {
    const file = fileInput.files && fileInput.files[0];
    if (!file) return;

    setStatus("正在解析 PDF…", "loading");
    uploadBtn.disabled = true;

    try {
      const form = new FormData();
      form.append("file", file);
      const parseRes = await fetch(API_BASE + "/api/parse-pdf", {
        method: "POST",
        body: form,
      });
      if (!parseRes.ok) {
        const err = await parseRes.json().catch(() => ({}));
        throw new Error(err.detail || "PDF 解析失败");
      }
      const { text } = await parseRes.json();
      if (!text || !text.trim()) throw new Error("PDF 未提取到文字");

      setStatus("正在分析简历（Phase 1）…", "loading");
      const reviewRes = await fetch(API_BASE + "/api/review", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!reviewRes.ok) {
        const err = await reviewRes.json().catch(() => ({}));
        throw new Error(err.detail || "分析失败");
      }
      const data = await reviewRes.json();
      renderPhase1(data);
      resultSection.classList.remove("hidden");
      setStatus("分析完成");
    } catch (e) {
      setStatus("错误: " + e.message, "error");
    } finally {
      uploadBtn.disabled = false;
    }
  });

  function renderPhase1(data) {
    summaryText.textContent = data.summary || "（无总结）";

    strengthsList.innerHTML = "";
    (data.strengths || []).forEach((s) => {
      const li = document.createElement("li");
      li.textContent = s;
      strengthsList.appendChild(li);
    });

    weaknessesList.innerHTML = "";
    (data.weaknesses || []).forEach((w) => {
      const li = document.createElement("li");
      li.textContent = w;
      weaknessesList.appendChild(li);
    });

    suggestionsList.innerHTML = "";
    const sug = data.suggestions || {};
    [
      ["keywords", "关键词"],
      ["formatting", "格式"],
      ["threshold", "门槛"],
    ].forEach(([key, label]) => {
      const v = sug[key];
      if (!v) return;
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      dd.textContent = v;
      suggestionsList.appendChild(dt);
      suggestionsList.appendChild(dd);
    });

    function renderExperienceCards(containerEl, items, dataSummary) {
      containerEl.innerHTML = "";
      (items || []).forEach((p) => {
        const card = document.createElement("details");
        card.className = "project-card";
        card.dataset.projectId = p.id;

        const summary = document.createElement("summary");
        summary.textContent = p.title || "未命名";
        card.appendChild(summary);

        const body = document.createElement("div");
        body.className = "project-body";
        body.innerHTML =
          '<div class="project-original">' +
          escapeHtml((p.original_text || "").slice(0, 500)) +
          (p.original_text && p.original_text.length > 500 ? "…" : "") +
          "</div>";

        if (p.analysis) {
          renderProjectAnalysis(body, p.analysis);
        } else {
          const placeholder = document.createElement("div");
          placeholder.className = "project-placeholder";
          placeholder.textContent = "点击展开后可加载「追问链」与「STAR 故事」";
          body.appendChild(placeholder);
        }

        card.appendChild(body);
        containerEl.appendChild(card);

        card.addEventListener("toggle", function () {
          if (card.open && !p.analysis && !card.dataset.loading) {
            loadPhase2(p.id, p.original_text, dataSummary, body, card, function (analysis) {
              p.analysis = analysis;
            });
          }
        });
      });
    }

    renderExperienceCards(projectsList, data.projects || [], data.summary);
    renderExperienceCards(workExperiencesList, data.work_experiences || [], data.summary);
  }

  function escapeHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  function renderProjectAnalysis(container, analysis) {
    const existing = container.querySelector(".tabs");
    if (existing) existing.remove();
    const next = container.querySelector(".tab-panel");
    if (next) next.remove();

    const chain = analysis.chain_of_inquiry || {};
    const star = analysis.star_story || {};

    const tabsDiv = document.createElement("div");
    tabsDiv.className = "tabs";
    const btn1 = document.createElement("button");
    btn1.textContent = "追问链";
    btn1.classList.add("active");
    const btn2 = document.createElement("button");
    btn2.textContent = "STAR 故事";
    tabsDiv.appendChild(btn1);
    tabsDiv.appendChild(btn2);

    const panel1 = document.createElement("div");
    panel1.className = "tab-panel active";
    panel1.innerHTML =
      '<div class="chain-level"><strong>L1 基础</strong><p>' +
      escapeHtml(chain.level_1_question || chain.level_1 || "-") +
      "</p></div>" +
      '<div class="chain-level"><strong>L2 挑战</strong><p>' +
      escapeHtml(chain.level_2_question || chain.level_2 || "-") +
      "</p></div>" +
      '<div class="chain-level"><strong>L3 极限</strong><p>' +
      escapeHtml(chain.level_3_question || chain.level_3 || "-") +
      "</p></div>";

    const panel2 = document.createElement("div");
    panel2.className = "tab-panel";
    const starText =
      typeof star === "string"
        ? star
        : star.full_script ||
          [star.situation, star.task, star.action, star.result].filter(Boolean).join("\n\n");
    panel2.innerHTML = '<div class="star-story">' + escapeHtml(starText || "（暂无）") + "</div>";

    container.appendChild(tabsDiv);
    container.appendChild(panel1);
    container.appendChild(panel2);

    btn1.onclick = function () {
      btn1.classList.add("active");
      btn2.classList.remove("active");
      panel1.classList.add("active");
      panel2.classList.remove("active");
    };
    btn2.onclick = function () {
      btn2.classList.add("active");
      btn1.classList.remove("active");
      panel2.classList.add("active");
      panel1.classList.remove("active");
    };
  }

  async function loadPhase2(projectId, projectText, summary, bodyEl, cardEl, onSuccess) {
    cardEl.dataset.loading = "1";
    const placeholder = bodyEl.querySelector(".project-placeholder");
    if (placeholder) {
      placeholder.className = "project-loading";
      placeholder.textContent = "正在生成追问链与 STAR 故事…";
    }
    try {
      const res = await fetch(API_BASE + "/api/projects/" + encodeURIComponent(projectId) + "/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_text: projectText, summary: summary || "" }),
      });
      if (!res.ok) throw new Error("Phase 2 请求失败");
      const analysis = await res.json();
      if (placeholder) placeholder.remove();
      renderProjectAnalysis(bodyEl, analysis);
      cardEl.removeAttribute("data-loading");
      if (onSuccess) onSuccess(analysis);
    } catch (e) {
      if (placeholder) {
        placeholder.className = "status error";
        placeholder.textContent = "加载失败: " + e.message;
      }
      cardEl.removeAttribute("data-loading");
    }
  }
})();
