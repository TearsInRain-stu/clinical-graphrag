#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
providers.py — P7.3 模型双后端

切换模型只改 .env：
    LLM_PROVIDER=openai | ollama
    LLM_BASE_URL=...
    LLM_MODEL=...
    LLM_API_KEY=...

用法：
    python providers.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Protocol

import requests

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_ENV = PROJECT_ROOT / ".env"


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env(DEFAULT_ENV)

CALL_TIMEOUT = 60
DEFAULT_OPENAI_BASE = "https://api.openai.com/v1"
DEFAULT_OLLAMA_BASE = "http://localhost:11434"
EMBED_DIM = int(os.getenv("EMBED_DIM", "512"))
INPUT_PRICE = float(os.getenv("LLM_INPUT_PRICE_PER_1M", "0") or 0)
OUTPUT_PRICE = float(os.getenv("LLM_OUTPUT_PRICE_PER_1M", "0") or 0)


class ProviderError(RuntimeError):
    """模型后端异常基类。"""


class AuthError(ProviderError):
    """401 / 缺少 key，不重试。"""


class ProviderUnavailable(ProviderError):
    """连接拒绝、超时等不可用状态。"""


def _strip_fence(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class Provider(Protocol):
    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 1200,
        json_mode: bool = False,
    ) -> str: ...

    def embed(self, texts: list[str]) -> list[list[float]]: ...

    def name(self) -> str: ...

    def health(self) -> dict[str, Any]: ...


class _BaseProvider:
    def __init__(self) -> None:
        self.usage: dict[str, Any] = {
            "calls": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "failures": 0,
            "est_cost": 0.0,
        }

    def _unavailable_message(self) -> str:
        return "模型后端不可用"

    def _request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        attempt = 0
        while True:
            try:
                response = requests.request(
                    method, url, timeout=CALL_TIMEOUT, **kwargs
                )
            except requests.exceptions.ConnectionError as exc:
                if attempt >= 2:
                    raise ProviderUnavailable(self._unavailable_message()) from exc
                attempt += 1
                time.sleep(0.8 * attempt)
                continue
            except requests.exceptions.Timeout as exc:
                if attempt >= 2:
                    raise ProviderUnavailable(
                        f"模型调用超时（{CALL_TIMEOUT}s）：{url}"
                    ) from exc
                attempt += 1
                time.sleep(0.8 * attempt)
                continue

            if response.status_code == 401:
                raise AuthError(
                    f"认证失败（401）：检查 LLM_API_KEY / LLM_BASE_URL；{url}"
                )
            if response.status_code == 429:
                if attempt >= 2:
                    raise ProviderError(f"限流（429），重试 2 次仍失败：{url}")
                attempt += 1
                time.sleep(2**attempt)
                continue
            if 500 <= response.status_code < 600:
                if attempt >= 2:
                    raise ProviderError(
                        f"服务端错误（{response.status_code}），重试 2 次仍失败：{url}"
                    )
                attempt += 1
                time.sleep(0.8 * attempt)
                continue
            if response.status_code >= 400:
                raise ProviderError(
                    f"HTTP {response.status_code}：{response.text[:400]}"
                )
            return response

    def _record_usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.usage["calls"] += 1
        self.usage["prompt_tokens"] += int(prompt_tokens or 0)
        self.usage["completion_tokens"] += int(completion_tokens or 0)
        self.usage["est_cost"] = round(
            self.usage["est_cost"]
            + (
                int(prompt_tokens or 0) * INPUT_PRICE
                + int(completion_tokens or 0) * OUTPUT_PRICE
            )
            / 1_000_000,
            6,
        )

    def _check_embeddings(self, vectors: list[list[float]]) -> list[list[float]]:
        if not vectors:
            raise ProviderError("嵌入接口没有返回向量")
        for vector in vectors:
            if len(vector) != EMBED_DIM:
                raise ProviderError(
                    f"维度不匹配：模型输出 {len(vector)}，配置 EMBED_DIM={EMBED_DIM}"
                )
        return vectors


class OpenAIProvider(_BaseProvider):
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        super().__init__()
        self.base_url = (
            base_url
            or os.getenv("OPENAI_BASE_URL")
            or os.getenv("LLM_BASE_URL")
            or DEFAULT_OPENAI_BASE
        ).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or "gpt-4o-mini"
        self.api_key = (
            api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        ).strip()
        self.embed_model = (
            os.getenv("OPENAI_EMBED_MODEL")
            or os.getenv("EMBED_MODEL", "text-embedding-3-small")
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _unavailable_message(self) -> str:
        return (
            f"无法连接 OpenAI 兼容端点（{self.base_url}）。"
            "检查网络/代理与 LLM_BASE_URL；或改 LLM_PROVIDER=ollama"
        )

    def name(self) -> str:
        return f"openai:{self.model}"

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 1200,
        json_mode: bool = False,
    ) -> str:
        if not self.api_key:
            self.usage["failures"] += 1
            raise AuthError("LLM_API_KEY 为空；请填写 key，或改 LLM_PROVIDER=ollama")

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            response = self._request(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
        except Exception:
            self.usage["failures"] += 1
            raise

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage") or {}
        self._record_usage(
            usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        )
        return _strip_fence(content)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not self.api_key:
            self.usage["failures"] += 1
            raise AuthError("LLM_API_KEY 为空，无法调用 /embeddings")
        response = self._request(
            "POST",
            f"{self.base_url}/embeddings",
            headers=self._headers(),
            json={"model": self.embed_model, "input": texts},
        )
        data = sorted(response.json()["data"], key=lambda item: item["index"])
        return self._check_embeddings([item["embedding"] for item in data])

    def health(self) -> dict[str, Any]:
        if not self.api_key:
            return {"ok": False, "latency_ms": 0, "detail": "LLM_API_KEY 为空"}
        started = time.perf_counter()
        try:
            response = requests.get(
                f"{self.base_url}/models",
                headers=self._headers(),
                timeout=5,
            )
            latency = int((time.perf_counter() - started) * 1000)
            if response.status_code == 200:
                return {"ok": True, "latency_ms": latency, "detail": self.model}
            return {
                "ok": False,
                "latency_ms": latency,
                "detail": f"HTTP {response.status_code}",
            }
        except Exception as exc:  # noqa: BLE001
            latency = int((time.perf_counter() - started) * 1000)
            return {"ok": False, "latency_ms": latency, "detail": str(exc)[:200]}


class OllamaProvider(_BaseProvider):
    def __init__(
        self, base_url: str | None = None, model: str | None = None
    ) -> None:
        super().__init__()
        base = (
            base_url
            or os.getenv("OLLAMA_BASE_URL")
            or os.getenv("LLM_BASE_URL")
            or DEFAULT_OLLAMA_BASE
        ).rstrip("/")
        if base.endswith("/v1"):
            base = base[:-3]
        self.base_url = base
        self.model = model or os.getenv("LLM_MODEL") or "qwen2.5:7b"
        self.embed_model = (
            os.getenv("OLLAMA_EMBED_MODEL") or os.getenv("EMBED_MODEL", "bge-m3")
        )
        self._embed_mode: str | None = None

    def _unavailable_message(self) -> str:
        return (
            f"Ollama 未启动？执行 ollama serve，或改 LLM_PROVIDER=openai"
            f"（当前 {self.base_url}）"
        )

    def name(self) -> str:
        return f"ollama:{self.model}"

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 1200,
        json_mode: bool = False,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            response = self._request(
                "POST", f"{self.base_url}/api/chat", json=payload
            )
        except Exception:
            self.usage["failures"] += 1
            raise

        data = response.json()
        content = data["message"]["content"]
        self._record_usage(
            data.get("prompt_eval_count", 0), data.get("eval_count", 0)
        )
        return _strip_fence(content)

    def _embed_mode_probe(self) -> str:
        if self._embed_mode is not None:
            return self._embed_mode
        try:
            probe = requests.post(
                f"{self.base_url}/api/embed",
                json={"model": self.embed_model, "input": ["x"]},
                timeout=30,
            )
        except requests.exceptions.ConnectionError as exc:
            raise ProviderUnavailable(self._unavailable_message()) from exc
        if probe.status_code == 404:
            self._embed_mode = "embeddings"
        elif probe.ok:
            self._embed_mode = "embed"
        else:
            raise ProviderError(
                f"Ollama /api/embed 探测失败：HTTP {probe.status_code}"
            )
        return self._embed_mode

    def embed(self, texts: list[str]) -> list[list[float]]:
        mode = self._embed_mode_probe()
        if mode == "embed":
            response = self._request(
                "POST",
                f"{self.base_url}/api/embed",
                json={"model": self.embed_model, "input": texts},
            )
            return self._check_embeddings(response.json()["embeddings"])

        vectors: list[list[float]] = []
        for text in texts:
            response = self._request(
                "POST",
                f"{self.base_url}/api/embeddings",
                json={"model": self.embed_model, "prompt": text},
            )
            vectors.append(response.json()["embedding"])
        return self._check_embeddings(vectors)

    def health(self) -> dict[str, Any]:
        started = time.perf_counter()
        try:
            response = requests.get(
                f"{self.base_url}/api/tags", timeout=5
            )
            latency = int((time.perf_counter() - started) * 1000)
            if response.status_code == 200:
                models = [item.get("name") for item in response.json().get("models", [])]
                detail = ", ".join(models[:5]) if models else self.model
                return {"ok": True, "latency_ms": latency, "detail": detail}
            return {
                "ok": False,
                "latency_ms": latency,
                "detail": f"HTTP {response.status_code}",
            }
        except Exception as exc:  # noqa: BLE001
            latency = int((time.perf_counter() - started) * 1000)
            return {"ok": False, "latency_ms": latency, "detail": str(exc)[:200]}


def get_provider(provider: str | None = None) -> Provider:
    name = (
        provider or os.getenv("LLM_PROVIDER") or "openai"
    ).strip().lower()
    if name in ("openai", "openai-compatible", "deepseek"):
        return OpenAIProvider()
    if name == "ollama":
        return OllamaProvider()
    raise ValueError(f"未知 LLM_PROVIDER：{name}（可选 openai / ollama）")


def cross_check(prompt: str) -> dict[str, Any]:
    """同一道题分别跑两个后端，检查纯文本/围栏/JSON 结构。"""
    results: dict[str, Any] = {}
    for provider_name in ("openai", "ollama"):
        try:
            provider = get_provider(provider_name)
        except Exception as exc:  # noqa: BLE001
            print(f"[{provider_name}] 初始化失败：{exc}")
            results[provider_name] = {"ok": False, "error": str(exc)[:200]}
            continue

        health = provider.health()
        print(f"[{provider_name}] {provider.name()} health={health}")
        if not health.get("ok"):
            results[provider_name] = {"ok": False, "health": health}
            continue

        try:
            text = provider.chat(
                [{"role": "user", "content": prompt}], max_tokens=64
            )
            has_fence = "```" in text
            print(
                f"[{provider_name}] len={len(text)} fence={has_fence} "
                f"preview={text[:80]!r}"
            )

            json_text = provider.chat(
                [
                    {
                        "role": "user",
                        "content": prompt + "\n只输出一个 JSON 对象，不要其他文字。",
                    }
                ],
                max_tokens=64,
                json_mode=True,
            )
            try:
                parsed = json.loads(json_text)
                json_ok = True
            except json.JSONDecodeError:
                parsed = None
                json_ok = False
            print(
                f"[{provider_name}] json_ok={json_ok} "
                f"keys={list(parsed) if isinstance(parsed, dict) else parsed}"
            )
            results[provider_name] = {
                "ok": not has_fence and json_ok,
                "len": len(text),
                "fence": has_fence,
                "json_ok": json_ok,
            }
        except Exception as exc:  # noqa: BLE001
            print(f"[{provider_name}] 调用失败：{exc}")
            results[provider_name] = {"ok": False, "error": str(exc)[:200]}

    print("CROSS_CHECK", results)
    return results


def _main() -> int:
    provider = get_provider()
    health = provider.health()
    print(provider.name(), health)
    if not health.get("ok"):
        print(
            "[WARN] 当前模型后端不可用。填写 .env 的 LLM_API_KEY，"
            "或启动 Ollama 后再跑。"
        )
        return 1

    in_text = provider.chat(
        [{"role": "user", "content": "只回复两个字：正常"}], max_tokens=16
    )
    print("CHAT", repr(in_text), "USAGE", provider.usage)

    try:
        vectors = provider.embed(["测试文本"])
    except Exception as exc:  # noqa: BLE001
        print("[WARN] 当前后端未提供 /embeddings，嵌入仍走 P7.2 本地模型：", exc)
    else:
        print("EMBED", len(vectors[0]), "DIM_OK", len(vectors[0]) == EMBED_DIM)
        if len(vectors[0]) != EMBED_DIM:
            return 1

    # 两个后端都健康时才做结构对照
    openai_health = OpenAIProvider().health()
    ollama_health = OllamaProvider().health()
    if openai_health.get("ok") and ollama_health.get("ok"):
        cross_check("只回复两个字：正常")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
