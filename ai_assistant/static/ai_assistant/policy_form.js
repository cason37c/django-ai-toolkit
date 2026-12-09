// 选「数据对象」→ 只显示该对象的字段（字段名在左，勾选在右）
(function () {
  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }
  ready(function () {
    var target = document.getElementById("id_target");
    var box = document.querySelector(".fcl");
    if (!target || !box) return;
    var empty = box.querySelector(".fcl__empty");
    var groups = Array.prototype.slice.call(box.querySelectorAll(".fcl__group"));
    function sync() {
      var sel = target.options[target.selectedIndex];
      var label = sel ? sel.textContent.trim() : "";
      var any = false;
      groups.forEach(function (g) {
        var match = g.getAttribute("data-group") === label;
        g.style.display = match ? "" : "none";
        if (match) any = true;
        if (!match) {
          Array.prototype.forEach.call(g.querySelectorAll("input"), function (i) { i.checked = false; });
        }
      });
      if (empty) empty.style.display = any ? "none" : "";
    }
    target.addEventListener("change", sync);
    sync();
  });
})();
