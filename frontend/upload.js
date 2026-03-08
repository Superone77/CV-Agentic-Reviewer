(function () {
  const form = document.getElementById("submit-form");
  const fileInput = document.getElementById("file-input");
  const emailInput = document.getElementById("email");
  const submitBtn = document.getElementById("submit-btn");
  const formStatus = document.getElementById("form-status");
  const uploadSection = document.getElementById("upload-section");
  const successSection = document.getElementById("success-section");
  const successTokenEl = document.getElementById("success-token");
  const copyTokenBtn = document.getElementById("copy-token-btn");
  const goReportLink = document.getElementById("go-report-link");

  // 未上传成功前不显示成功区
  successSection.classList.add("hidden");
  successSection.setAttribute("aria-hidden", "true");

  function setStatus(msg, type) {
    formStatus.textContent = msg;
    formStatus.className = "status " + (type || "");
  }

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    const email = emailInput.value.trim();
    const file = fileInput.files && fileInput.files[0];
    if (!file) {
      setStatus("请选择 PDF 文件", "error");
      return;
    }
    setStatus("正在上传并解析…", "loading");
    submitBtn.disabled = true;
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("email", email);
      formData.append("position_description", document.getElementById("position").value.trim());
      const res = await fetch("/api/submit", { method: "POST", body: formData });
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) {
        setStatus("提交失败：" + (data.detail || res.statusText), "error");
        submitBtn.disabled = false;
        return;
      }
      const token = data.token;
      if (!token) {
        setStatus("未返回 Token", "error");
        submitBtn.disabled = false;
        return;
      }
      uploadSection.classList.add("hidden");
      successSection.classList.remove("hidden");
      successSection.setAttribute("aria-hidden", "false");
      successTokenEl.textContent = token;
      goReportLink.href = "/report.html?token=" + encodeURIComponent(token);
      setStatus("");
    } catch (err) {
      setStatus("请求失败：" + err.message, "error");
    } finally {
      submitBtn.disabled = false;
    }
  });

  copyTokenBtn.addEventListener("click", function () {
    const token = successTokenEl.textContent;
    if (!token) return;
    navigator.clipboard.writeText(token).then(function () {
      copyTokenBtn.textContent = "已复制";
      setTimeout(function () { copyTokenBtn.textContent = "复制"; }, 2000);
    });
  });
})();
