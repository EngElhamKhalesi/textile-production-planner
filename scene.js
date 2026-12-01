/* Optional classic-script enhancement. The planner never depends on this file. */
(function (global) {
  "use strict";
  global.TextilePlannerScene = {
    initScene: function (host, status) {
      if (!host || !status) return;
      status.textContent = "نمای سه‌بعدی اختیاری است و برای صفحهٔ اصلی لازم نیست.";
    }
  };
}(window));
