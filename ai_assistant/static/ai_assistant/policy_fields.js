// 选完数据对象立刻渲染字段表，不用先保存。
// 字段元数据由表单塞进 #id_target 的 data 属性里。
(function () {
  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  ready(function () {
    var target = document.getElementById("id_target");
    if (!target) return;
    var map = {};
    var current = {};
    try { map = JSON.parse(target.dataset.fields || "{}"); } catch (e) { map = {}; }
    try { current = JSON.parse(target.dataset.current || "{}"); } catch (e) { current = {}; }

    // 在「数据对象」下面插一个容器
    var row = target.closest(".form-row") || target.parentNode;
    var box = document.createElement("div");
    box.className = "form-row field-field_rules";
    box.innerHTML =
      '<div><div class="flex flex-col gap-2"><label>字段策略</label>' +
      '<div class="fcl" id="field-rule-box"></div></div></div>';
    row.parentNode.insertBefore(box, row.nextSibling);

    var holder = box.querySelector("#field-rule-box");

    function render() {
      var opt = target.options[target.selectedIndex];
      var label = opt ? opt.textContent.trim() : "";
      var fields = map[label] || [];
      if (!fields.length) {
        holder.innerHTML = '<p class="fcl__empty">请先选择数据对象</p>';
        return;
      }
      var html = '<div class="fcl__group">';
      fields.forEach(function (f) {
        var value = current[f.name] || "allow";
        html +=
          '<label class="fcl__row"><span class="fcl__name">' + f.label + "</span>" +
          '<select name="field_rule__' + f.name + '" class="fcl__select">' +
          '<option value="allow"' + (value === "allow" ? " selected" : "") + ">允许上传</option>" +
          '<option value="mask"' + (value === "mask" ? " selected" : "") + ">脱敏（***）</option>" +
          '<option value="deny"' + (value === "deny" ? " selected" : "") + ">禁止（[已屏蔽]）</option>" +
          "</select></label>";
      });
      html += "</div>";
      holder.innerHTML = html;
    }

    target.addEventListener("change", render);
    render();
  });
})();
