(function () {
  const toggle = document.querySelector(".menu-toggle");
  const panel = document.getElementById("header-panel");
  const nav = document.getElementById("site-nav");
  const year = document.getElementById("year");
  const form = document.getElementById("appointment");
  const success = document.getElementById("form-success");

  if (year) year.textContent = String(new Date().getFullYear());

  function setNav(open) {
    if (!toggle || !panel) return;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    panel.classList.toggle("is-open", open);
  }

  if (toggle && panel) {
    toggle.addEventListener("click", function () {
      setNav(toggle.getAttribute("aria-expanded") !== "true");
    });
    panel.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function (event) {
        var href = link.getAttribute("href") || "";
        setNav(false);
        if (href.charAt(0) !== "#") return;
        var target = document.querySelector(href);
        if (!target) return;
        event.preventDefault();
        requestAnimationFrame(function () {
          requestAnimationFrame(function () {
            target.scrollIntoView();
            if (history.replaceState) history.replaceState(null, "", href);
          });
        });
      });
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") setNav(false);
    });
  }

  const navLinks = nav ? nav.querySelectorAll("a[href^='#']") : [];
  function updateCurrent() {
    var id = "";
    document.querySelectorAll("main section[id], #top").forEach(function (section) {
      var top = section.getBoundingClientRect().top;
      if (top <= 180) id = section.id;
    });
    navLinks.forEach(function (link) {
      var match = link.getAttribute("href") === "#" + id || (id === "top" && link.getAttribute("href") === "#top");
      if (match) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
  }
  if (navLinks.length) {
    updateCurrent();
    window.addEventListener("scroll", updateCurrent, { passive: true });
  }

  function showError(field, message) {
    var wrap = field.closest(".field");
    var error = document.querySelector('[data-error-for="' + field.id + '"]');
    if (wrap) wrap.classList.toggle("is-invalid", Boolean(message));
    if (error) {
      error.hidden = !message;
      error.textContent = message || "";
    }
    field.setAttribute("aria-invalid", message ? "true" : "false");
  }

  function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
  }

  function isValidPhone(value) {
    var digits = value.replace(/\D/g, "");
    return digits.length >= 8 && digits.length <= 15;
  }

  var started = document.getElementById("started_at");
  if (started) started.value = String(Date.now());

  if (form) {
    var pending = document.getElementById("form-pending");
    var fail = document.getElementById("form-error");
    var submitBtn = document.getElementById("enquiry-submit") || form.querySelector("[type=submit]");

    function hideStatus() {
      if (success) success.hidden = true;
      if (pending) pending.hidden = true;
      if (fail) fail.hidden = true;
    }

    function showBox(el) {
      hideStatus();
      if (!el) return;
      el.hidden = false;
      el.focus();
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var fields = {
        name: form.elements.namedItem("name"),
        phone: form.elements.namedItem("phone"),
        email: form.elements.namedItem("email"),
        date: form.elements.namedItem("date"),
        time: form.elements.namedItem("time"),
        service: form.elements.namedItem("service")
      };
      var valid = true;
      var firstInvalid = null;

      Object.keys(fields).forEach(function (key) { showError(fields[key], ""); });
      hideStatus();

      if (!fields.name.value.trim()) {
        showError(fields.name, "Please enter your full name.");
        valid = false; firstInvalid = firstInvalid || fields.name;
      }
      if (!fields.phone.value.trim()) {
        showError(fields.phone, "Please enter a phone number.");
        valid = false; firstInvalid = firstInvalid || fields.phone;
      } else if (!isValidPhone(fields.phone.value.trim())) {
        showError(fields.phone, "Enter a valid phone number (8–15 digits).");
        valid = false; firstInvalid = firstInvalid || fields.phone;
      }
      if (!fields.email.value.trim()) {
        showError(fields.email, "Please enter your email address.");
        valid = false; firstInvalid = firstInvalid || fields.email;
      } else if (!isValidEmail(fields.email.value.trim())) {
        showError(fields.email, "Enter a valid email, such as name@example.com.");
        valid = false; firstInvalid = firstInvalid || fields.email;
      }
      if (!fields.date.value) {
        showError(fields.date, "Please choose a preferred date.");
        valid = false; firstInvalid = firstInvalid || fields.date;
      }
      if (!fields.time.value) {
        showError(fields.time, "Please choose a preferred time.");
        valid = false; firstInvalid = firstInvalid || fields.time;
      }
      if (!fields.service.value) {
        showError(fields.service, "Please select a service.");
        valid = false; firstInvalid = firstInvalid || fields.service;
      }

      if (!valid) {
        if (firstInvalid) firstInvalid.focus();
        return;
      }

      var messageField = form.elements.namedItem("message");
      var startedField = form.elements.namedItem("started_at");
      var honeyField = form.elements.namedItem("company");
      var payload = {
        name: fields.name.value.trim(),
        email: fields.email.value.trim(),
        phone: fields.phone.value.trim(),
        date: fields.date.value,
        time: fields.time.value,
        service: fields.service.value,
        message: messageField ? messageField.value.trim() : "",
        started_at: startedField ? startedField.value : "",
        company: honeyField ? honeyField.value : ""
      };

      var originalLabel = submitBtn ? submitBtn.textContent : "Submit";
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Sending…";
      }

      function readJson(res) {
        return res.json().then(function (data) {
          return { res: res, data: data || {} };
        }).catch(function () {
          return { res: res, data: {} };
        });
      }

      function finish() {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = originalLabel;
        }
      }

      function deliver() {
        var outbound = {
          name: payload.name,
          email: payload.email,
          phone: payload.phone,
          preferred_date: payload.date,
          preferred_time: payload.time,
          service: payload.service,
          message: payload.message || "(none)",
          source: "Kabre Centre website Quick Enquiry form",
          _subject: "New appointment enquiry from the Kabre Centre website",
          _template: "table",
          _captcha: "false",
          _replyto: payload.email
        };
        return fetch("https://formsubmit.co/ajax/drkabre@gmail.com", {
          method: "POST",
          headers: { "content-type": "application/json", accept: "application/json" },
          body: JSON.stringify(outbound)
        }).then(readJson).then(function (sent) {
          finish();
          var msg = String((sent.data && sent.data.message) || "");
          if (/activat/i.test(msg)) {
            showBox(pending);
            return;
          }
          if (sent.data && String(sent.data.success) === "true") {
            showBox(success);
            form.reset();
            if (started) started.value = String(Date.now());
            return;
          }
          showBox(fail);
        });
      }

      fetch("/api/enquiry", {
        method: "POST",
        headers: { "content-type": "application/json", accept: "application/json" },
        body: JSON.stringify(payload)
      }).then(readJson).then(function (result) {
        if (result.data && result.data.ok) {
          return deliver();
        }
        finish();
        if (result.data && result.data.field && fields[result.data.field]) {
          showError(fields[result.data.field], result.data.error || "Please check this field.");
          fields[result.data.field].focus();
          return;
        }
        showBox(fail);
      }).catch(function () {
        finish();
        showBox(fail);
      });
    });

    form.addEventListener("input", function (event) {
      if (event.target && event.target.id) showError(event.target, "");
    });
    form.addEventListener("change", function (event) {
      if (event.target && event.target.id) showError(event.target, "");
    });
  }
})();
