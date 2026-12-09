// 选完数据对象立刻渲染字段表，不用先保存。
// 字段元数据由表单塞进 #id_target 的 data 属性里。
(function () {
  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  function parse(raw) {
    try {
      return JSON.parse(raw || "{}");
    } catch (e) {
      return {};
    }
  }

  ready(function () {
    var target = document.getElementById("id_target");
    if (!target) return;

    var map = parse(target.dataset.fields);
    var current = parse(target.dataset.current);

    // 挂在所在 fieldset 末尾，unfold 下比 .form-row 稳
    var host = target.closest("fieldset") || target.closest(".form-row") || target.parentNode;
    var box = document.createElement("div");
    box.className = "form-row field-field_rules";
    var label = document.createElement("label");
    label.textContent = "字段策略";
    var holder = document.createElement("div");
    holder.className = "fcl";
    box.appendChild(label);
    box.appendChild(holder);
    host.appendChild(box);

    var MODES = [
      ["allow", "允许上传"],
      ["mask", "脱敏（***）"],
      ["deny", "禁止（[已屏蔽]）"],
    ];

    function render() {
      holder.textContent = "";
      var opt = target.options[target.selectedIndex];
      // 用 option 的 value（标识符）匹配，中文名重名也不会串
      var key = opt ? opt.value : "";
      var fields = map[key] || [];
      if (!fields.length) {
        var empty = document.createElement("p");
        empty.className = "fcl__empty";
        empty.textContent = "请先选择数据对象";
        holder.appendChild(empty);
        return;
      }
      fields.forEach(function (f) {
        var row = document.createElement("label");
        row.className = "fcl__row";

        var name = document.createElement("span");
        name.className = "fcl__name";
        name.textContent = f.label;
        row.appendChild(name);

        var select = document.createElement("select");
        select.className = "fcl__select";
        select.name = "field_rule__" + f.name;
        var value = current[f.name] || "allow";
        MODES.forEach(function (pair) {
          var option = document.createElement("option");
          option.value = pair[0];
          option.textContent = pair[1];
          if (pair[0] === value) option.selected = true;
          select.appendChild(option);
        });
        row.appendChild(select);
        holder.appendChild(row);
      });
    }

    target.addEventListener("change", render);
    render();
  });
})();
