"""业务前台的 SPA 外壳。

前端是独立构建的 Vue 应用（frontend/spa），Django 只负责把 HTML 壳和静态资源发出去。
"""
from django.views.generic import TemplateView


class SpaView(TemplateView):
    template_name = "webapp/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "网络资产管理"
        return context
