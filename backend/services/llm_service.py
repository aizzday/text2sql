"""
LLM 服务抽象层
===============
支持多 LLM 提供商切换，当前内置 Claude 和 OpenAI。
通过 config.py 的 llm_provider 字段选择使用哪个。
"""

from abc import ABC, abstractmethod
from typing import Optional
from config import settings


class LLMProvider(ABC):
    """LLM 提供商抽象基类"""

    @abstractmethod
    def generate_sql(self, system_prompt: str, user_prompt: str) -> str:
        """
        根据系统提示和用户请求生成 SQL。

        Args:
            system_prompt: 包含表结构的系统提示
            user_prompt: 用户的自然语言查询

        Returns:
            生成的 SQL 语句
        """
        ...


class ClaudeProvider(LLMProvider):
    """Claude API 实现"""

    def __init__(self):
        self.api_key = settings.claude_api_key
        self.model = settings.claude_model

    def generate_sql(self, system_prompt: str, user_prompt: str) -> str:
        # 延迟导入，避免未安装 SDK 时整体崩溃
        try:
            import anthropic
        except ImportError:
            raise RuntimeError("未安装 anthropic SDK，请执行: pip install anthropic")

        if not self.api_key:
            raise RuntimeError("未配置 CLAUDE_API_KEY 环境变量")

        client = anthropic.Anthropic(api_key=self.api_key)
        response = client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            max_tokens=2048,
        )
        return response.content[0].text


class OpenAIProvider(LLMProvider):
    """OpenAI API 实现"""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.model = settings.openai_model

    def generate_sql(self, system_prompt: str, user_prompt: str) -> str:
        try:
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("未安装 openai SDK，请执行: pip install openai")

        if not self.api_key:
            raise RuntimeError("未配置 OPENAI_API_KEY 环境变量")

        client = OpenAI(api_key=self.api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=2048,
        )
        return response.choices[0].message.content


class DeepSeekProvider(LLMProvider):
    """DeepSeek API 实现（兼容 OpenAI 格式）"""

    def __init__(self):
        self.api_key = settings.deepseek_api_key
        self.model = settings.deepseek_model

    def generate_sql(self, system_prompt: str, user_prompt: str) -> str:
        try:
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("未安装 openai SDK，请执行: pip install openai")

        if not self.api_key:
            raise RuntimeError("未配置 DEEPSEEK_API_KEY 环境变量")

        # DeepSeek 兼容 OpenAI 格式，只需修改 base_url
        client = OpenAI(api_key=self.api_key, base_url="https://api.deepseek.com")
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=2048,
        )
        return response.choices[0].message.content


def get_llm_provider(provider_name: Optional[str] = None) -> LLMProvider:
    """
    工厂函数：根据名称返回对应的 LLM 提供商实例。

    Args:
        provider_name: "claude" / "openai" / "deepseek"，默认使用配置中的设置

    Returns:
        LLMProvider 子类实例
    """
    name = (provider_name or settings.llm_provider).lower()
    providers = {
        "claude": ClaudeProvider,
        "openai": OpenAIProvider,
        "deepseek": DeepSeekProvider,
    }
    if name not in providers:
        raise ValueError(f"不支持的 LLM 提供商: {name}，可选: {list(providers.keys())}")
    return providers[name]()
