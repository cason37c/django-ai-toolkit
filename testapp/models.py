"""框架测试用的最小业务 app（不随包发布）。

存在的理由：框架自己的测试不该依赖示例项目 `assets`。
这里只放一个模型 + 两个工具，够跑「序列化器生成 schema / 合规过滤 / 权限」这些用例。
"""
from django.db import models


class Widget(models.Model):
    name = models.CharField("名称", max_length=64)
    hostname = models.CharField("主机名", max_length=64, blank=True, default="")
    note = models.CharField("备注", max_length=200, blank=True, default="")
    status = models.CharField("状态", max_length=16, default="active")

    class Meta:
        verbose_name = "部件"
        verbose_name_plural = "部件"

    def __str__(self) -> str:
        return self.name
