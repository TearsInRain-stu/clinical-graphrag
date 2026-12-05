#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llm_client.py — 极简 LLM 客户端（OpenAI 兼容 /chat/completions）

设计约束：
1. 不依赖任何厂商 SDK。换供应商只改 .env 三行。
2. 只用标准库（urllib），不给演示环境增加安装负担。
3. 没有 API key 时不抛异常，返回 None，由上层降级——这是「无 key 也能演示」的前提。

环境变量（项目根目录 .env）：
    LLM_BASE_URL / LLM_API_KEY / LLM_MODEL / LLM_TIMEOUT / LLM_MAX_RETRIES / LLM_DISABLED
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

_ENV_LOADED = False
_USAGE = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "failures": 0}


def _load_env() -> None:
    """读取项目根目录的 .env（不覆盖已存在的环境变量）。"""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    _ENV_LOADED = True
    path = Path(__file__).resolve().parent / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def config() -> dict[str, Any]:
    _load_env()
    return {
        "base_url": os.environ.get("LLM_BASE_URL", "").rstrip("/"),
        "api_key": os.environ.get("LLM_API_KEY", "").strip(),
        "model": os.environ.get("LLM_MODEL", ""),
        "timeout": float(os.environ.get("LLM_TIMEOUT", "30")),
        "retries": int(os.environ.get("LLM_MAX_RETRIES", "2")),
        "disabled": os.environ.get("LLM_DISABLED", "0") == "1",
    }


def enabled() -> bool:
    cfg = config()
    return bool(cfg["api_key"] and cfg["base_url"] and cfg["model"] and not cfg["disabled"])


def usage() -> dict[str, int]:
    return dict(_USAGE)


def chat(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.1,
    max_tokens: int = 1200,
    json_mode: bool = False,
) -> str | None:
    """返回助手回复文本；未配置或调用失败时返回 None。"""
    if not enabled():
        return None

    cfg = config()
    payload: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        cfg["base_url"] + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['api_key']}",
        },
        method="POST",
    )

    delay = 1.0
    for attempt in range(cfg["retries"] + 1):
        try:
            with urllib.request.urlopen(req, timeout=cfg["timeout"]) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            _USAGE["calls"] += 1
            u = data.get("usage") or {}
            _USAGE["prompt_tokens"] += int(u.get("prompt_tokens", 0))
            _USAGE["completion_tokens"] += int(u.get("completion_tokens", 0))
            return data["choices"][0]["message"]["content"]

        except urllib.error.HTTPError as exc:
            code = exc.code
            if code == 401:                     # 配置错，重试无意义
                _USAGE["failures"] += 1
                return None
            if code == 429 or 500 <= code < 600:
                if attempt < cfg["retries"]:
                    time.sleep(delay)
                    delay *= 2
                    continue
            _USAGE["failures"] += 1
            return None

        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
            if attempt < cfg["retries"]:
                time.sleep(delay)
                delay *= 2
                continue
            _USAGE["failures"] += 1
            return None

    return None


if __name__ == "__main__":
    print("enabled:", enabled())
    print("config :", {k: ("***" if k == "api_key" and v else v)
                       for k, v in config().items()})
    if enabled():
        print(chat([{"role": "user", "content": "回复两个字：正常"}], max_tokens=16))
    print("usage  :", usage())
