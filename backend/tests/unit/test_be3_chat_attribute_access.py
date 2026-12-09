"""BE-3 回归探针：锁定 seo_chat.send_message 的属性访问修复（防 TypeError）。

变异 D：把 send_message 的 `response.content` 改回 `response["content"]`（字典下标）
→ chatbot.chat 实际返回 ChatMessage dataclass，下标访问抛 TypeError ⇒ 本探针打红；
还原为属性访问 ⇒ 转绿。这是 C-S2「发送报错」的真实诱因之一。
"""
import inspect

from backend.routers import seo_chat
from backend.services.seo_chatbot import SEOChatbot


def test_send_message_uses_chatmessage_attribute_access():
    src = inspect.getsource(seo_chat.send_message)
    # 必须：属性访问，不得回到字典下标
    assert "response.content" in src, "回归：send_message 应用 ChatMessage 属性访问 response.content"
    assert 'response["content"]' not in src, "缺陷：仍在用字典下标访问 dataclass，会 TypeError"
    assert 'response.get("attachments"' not in src, "缺陷：attachments 仍用字典 get 访问 dataclass"
    # 必须先落库再发，失败走保留分支
    assert "persist_user_message" in src, "用户消息必须先落库（发之前）"
    assert "persist_user_failure" in src, "失败必须走保留分支，不清库不丢消息"


def test_chatbot_chat_returns_dataclass():
    """锁定 chatbot.chat 返回 ChatMessage dataclass（决定上条必须属性访问）。"""
    import dataclasses
    from backend.services.seo_chatbot import ChatMessage
    assert dataclasses.is_dataclass(ChatMessage)
    # 返回注解（文件用了 future annotations，注解是字符串）
    hints = __import__("typing").get_type_hints(SEOChatbot.chat)
    assert hints["return"] is ChatMessage
    # 属性存在
    m = ChatMessage(id="x", role="assistant", content="hi")
    assert m.content == "hi" and m.attachments == []
