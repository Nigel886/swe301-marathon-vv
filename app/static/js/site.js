/* Shared page motion: countdown, animated race route and small flourishes. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- Countdown for pages that render [data-countdown="YYYY-MM-DD"] ----
  var countdownNodes = Array.prototype.slice.call(document.querySelectorAll("[data-countdown]"));
  if (countdownNodes.length) {
    var daysUntil = function (isoDate) {
      var target = new Date(isoDate + "T00:00:00");
      if (isNaN(target.getTime())) return null;
      return Math.max(0, Math.ceil((target.getTime() - Date.now()) / 86400000));
    };

    var renderCountdown = function () {
      countdownNodes.forEach(function (node) {
        var days = daysUntil(node.getAttribute("data-countdown"));
        if (days === null) return;
        var output = node.querySelector("[data-countdown-days]");
        if (!output) return;
        var next = String(days);
        if (output.textContent !== next) {
          output.textContent = next;
          if (!reduceMotion) {
            output.classList.remove("pop");
            void output.offsetWidth;
            output.classList.add("pop");
          }
        }
      });
    };

    renderCountdown();
    window.setInterval(renderCountdown, 30000);
  }

  // ---- Animated race route on the sign-in / register visual ----
  var route = document.querySelector(".visual-route");
  if (!route || reduceMotion) return;

  var mainPath = route.querySelector(".route-main");
  var shadowPath = route.querySelector(".route-shadow");
  var runner = route.querySelector(".route-runner");
  if (!mainPath) return;

  var length = mainPath.getTotalLength();

  if (length) {
    [mainPath, shadowPath].forEach(function (path) {
      if (!path) return;
      path.style.strokeDasharray = String(length);
      path.style.strokeDashoffset = String(length);
      path.getBoundingClientRect();
      path.style.transition = "stroke-dashoffset 1.6s cubic-bezier(0.4, 0, 0.2, 1)";
      path.style.strokeDashoffset = "0";
    });

    window.setTimeout(function () {
      [mainPath, shadowPath].forEach(function (path) {
        if (!path) return;
        path.style.strokeDasharray = "";
        path.style.strokeDashoffset = "";
        path.style.transition = "";
      });
    }, 1800);
  }

  // A glowing dot keeps running around the course.
  if (runner && length) {
    runner.style.opacity = "1";
    var lap = 9000;
    var startedAt = null;
    var step = function (now) {
      if (startedAt === null) startedAt = now;
      var progress = ((now - startedAt) % lap) / lap;
      var point = mainPath.getPointAtLength(progress * length);
      runner.setAttribute("cx", point.x.toFixed(2));
      runner.setAttribute("cy", point.y.toFixed(2));
      window.requestAnimationFrame(step);
    };
    window.requestAnimationFrame(step);
  }
})();
