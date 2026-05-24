"""
🔧 Patch LiteLLM
"""

import os
os.environ["LITELLM_DROP_PARAMS"] = "true"


def _clean_messages(messages):
    if not messages:
        return messages
    cleaned = []
    for msg in messages:
        if isinstance(msg, dict):
            clean = {
                k: v for k, v in msg.items()
                if k not in ("cache_breakpoint", "cache_control", "cache_read")
            }
            cleaned.append(clean)
        else:
            cleaned.append(msg)
    return cleaned


def _fix_tool_schema(tools):
    """★★★ แก้ Tool schema ให้ Groq รับได้ ★★★"""
    if not tools:
        return tools

    fixed = []
    for t in tools:
        if isinstance(t, dict):
            t = dict(t)
            if "function" in t:
                func = dict(t["function"])
                params = func.get("parameters", {})
                if isinstance(params, dict):
                    params = dict(params)
                    # ★ ถ้ามี required แต่ไม่มี properties → เพิ่ม
                    if "required" in params and "properties" not in params:
                        params["properties"] = {}
                    # ★ ต้องมี type
                    if "type" not in params:
                        params["type"] = "object"
                    func["parameters"] = params
                t["function"] = func
            fixed.append(t)
        else:
            fixed.append(t)

    return fixed


def apply():
    import litellm

    litellm.drop_params = True
    litellm.cache = None

    _orig = litellm.completion

    def patched(*args, **kwargs):
        # ลบ cache จาก messages
        if "messages" in kwargs:
            kwargs["messages"] = _clean_messages(kwargs["messages"])

        # ★★★ แก้ tool schema ★★★
        if "tools" in kwargs:
            kwargs["tools"] = _fix_tool_schema(kwargs["tools"])

        # ลบ cache params
        for k in list(kwargs.keys()):
            if "cache" in k.lower() and k != "caching":
                del kwargs[k]

        return _orig(*args, **kwargs)

    litellm.completion = patched

    # Patch async ด้วย
    if hasattr(litellm, "acompletion"):
        _orig_async = litellm.acompletion

        async def patched_async(*args, **kwargs):
            if "messages" in kwargs:
                kwargs["messages"] = _clean_messages(kwargs["messages"])
            if "tools" in kwargs:
                kwargs["tools"] = _fix_tool_schema(kwargs["tools"])
            for k in list(kwargs.keys()):
                if "cache" in k.lower() and k != "caching":
                    del kwargs[k]
            return await _orig_async(*args, **kwargs)

        litellm.acompletion = patched_async

    print("[Patch] ✅ LiteLLM patched (cache + tool schema)")