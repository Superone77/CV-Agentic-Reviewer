(function () {
  const tokenEntry = document.getElementById("token-entry");
  const tokenInput = document.getElementById("token-input");
  const loadReportBtn = document.getElementById("load-report-btn");
  const pendingView = document.getElementById("pending-view");
  const retryBtn = document.getElementById("retry-btn");
  const failedView = document.getElementById("failed-view");
  const failedMessage = document.getElementById("failed-message");
  const reportView = document.getElementById("report-view");

  function getToken() {
    const params = new URLSearchParams(window.location.search);
    return params.get("token") || tokenInput.value.trim();
  }

  function showView(which) {
    tokenEntry.classList.add("hidden");
    pendingView.classList.add("hidden");
    failedView.classList.add("hidden");
    reportView.classList.add("hidden");
    tokenEntry.setAttribute("aria-hidden", "true");
    pendingView.setAttribute("aria-hidden", "true");
    failedView.setAttribute("aria-hidden", "true");
    reportView.setAttribute("aria-hidden", "true");
    if (which === "entry") {
      tokenEntry.classList.remove("hidden");
      tokenEntry.setAttribute("aria-hidden", "false");
    } else if (which === "pending") {
      pendingView.classList.remove("hidden");
      pendingView.setAttribute("aria-hidden", "false");
    } else if (which === "failed") {
      failedView.classList.remove("hidden");
      failedView.setAttribute("aria-hidden", "false");
    } else if (which === "report") {
      reportView.classList.remove("hidden");
      reportView.setAttribute("aria-hidden", "false");
    }
  }

  function escapeHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  /** 将 Markdown 转为安全 HTML（支持 **粗体**、列表、换行等） */
  function markdownToHtml(md) {
    if (md == null || String(md).trim() === "") return "";
    const raw = typeof marked !== "undefined" ? marked.parse(String(md), { gfm: true }) : escapeHtml(md).replace(/\n/g, "<br>");
    return typeof DOMPurify !== "undefined" ? DOMPurify.sanitize(raw, { ALLOWED_TAGS: ["p", "br", "strong", "em", "ul", "ol", "li", "h1", "h2", "h3", "h4", "code", "pre", "a", "blockquote"] }) : raw;
  }

  function renderReport(report) {
    document.getElementById("content-summary").innerHTML = markdownToHtml(report.summary || "（无）") || "<p>（无）</p>";

    const strengthsEl = document.getElementById("content-strengths");
    strengthsEl.innerHTML = "";
    (report.strengths || []).forEach(function (cat) {
      const h = document.createElement("h4");
      h.textContent = cat.category;
      strengthsEl.appendChild(h);
      const ul = document.createElement("ul");
      (cat.items || []).forEach(function (item) {
        const li = document.createElement("li");
        li.innerHTML = markdownToHtml(item);
        ul.appendChild(li);
      });
      strengthsEl.appendChild(ul);
    });

    const weaknessesEl = document.getElementById("content-weaknesses");
    weaknessesEl.innerHTML = "";
    (report.weaknesses || []).forEach(function (cat) {
      const h = document.createElement("h4");
      h.textContent = cat.category;
      weaknessesEl.appendChild(h);
      const ul = document.createElement("ul");
      (cat.items || []).forEach(function (item) {
        const li = document.createElement("li");
        li.innerHTML = markdownToHtml(item);
        ul.appendChild(li);
      });
      weaknessesEl.appendChild(ul);
    });

    const commentsEl = document.getElementById("content-comments");
    commentsEl.innerHTML = "";
    (report.detailed_comments || []).forEach(function (sec) {
      const h = document.createElement("h4");
      h.textContent = sec.heading;
      commentsEl.appendChild(h);
      const div = document.createElement("div");
      div.className = "comment-content report-md";
      div.innerHTML = markdownToHtml(sec.content);
      commentsEl.appendChild(div);
    });

    const questionsEl = document.getElementById("content-questions");
    questionsEl.innerHTML = "";
    (report.questions || []).forEach(function (grp) {
      const h = document.createElement("h4");
      h.textContent = grp.item_title;
      questionsEl.appendChild(h);
      const ol = document.createElement("ol");
      (grp.questions || []).forEach(function (q) {
        const li = document.createElement("li");
        li.innerHTML = markdownToHtml(q);
        ol.appendChild(li);
      });
      questionsEl.appendChild(ol);
    });

    const overallEl = document.getElementById("content-overall");
    overallEl.innerHTML = "";
    if (report.overall_score != null) {
      const p = document.createElement("p");
      p.className = "overall-score";
      p.textContent = "匹配度评分：" + report.overall_score + "/10";
      overallEl.appendChild(p);
    }
    const div = document.createElement("div");
    div.className = "overall-content report-md";
    div.innerHTML = markdownToHtml(report.overall_assessment || "（无）");
    overallEl.appendChild(div);

    // TOC
    const tocNav = document.getElementById("toc-nav");
    tocNav.innerHTML = "";
    ["summary", "strengths", "weaknesses", "comments", "questions", "overall"].forEach(function (id) {
      const a = document.createElement("a");
      a.href = "#sec-" + id;
      a.textContent = document.getElementById("sec-" + id).querySelector("h2").textContent;
      tocNav.appendChild(a);
    });
  }

  async function fetchReport() {
    const token = getToken();
    if (!token) {
      showView("entry");
      return;
    }
    // 有 token 才可能显示 pending；仅 status===completed 时显示报告内容
    try {
      const res = await fetch("/api/report?token=" + encodeURIComponent(token));
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) {
        showView("failed");
        failedMessage.textContent = data.detail || "报告不存在或 Token 无效";
        return;
      }
      if (data.status === "completed" && data.report) {
        showView("report");
        renderReport(data.report);
        return;
      }
      if (data.status === "failed") {
        showView("failed");
        failedMessage.textContent = data.error || "生成失败";
        return;
      }
      showView("pending");
    } catch (err) {
      showView("failed");
      failedMessage.textContent = "请求失败：" + err.message;
    }
  }

  loadReportBtn.addEventListener("click", fetchReport);
  retryBtn.addEventListener("click", fetchReport);

  // 从 URL 读取 token
  if (getToken()) {
    tokenInput.value = getToken();
    fetchReport();
  } else {
    showView("entry");
  }
})();
