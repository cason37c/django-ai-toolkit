"""工具执行期的异常。"""


class ToolError(Exception):
    """工具执行失败，会被转成结构化的 tool result 交给模型。"""

    def __init__(self, code: str, message: str, detail=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail

    def to_payload(self) -> dict:
        payload = {"ok": False, "error": {"code": self.code, "message": self.message}}
        if self.detail is not None:
            payload["error"]["detail"] = self.detail
        return payload


class ToolPermissionDenied(ToolError):
    def __init__(self, message: str = "当前账号没有执行该操作的权限"):
        super().__init__("permission_denied", message)
