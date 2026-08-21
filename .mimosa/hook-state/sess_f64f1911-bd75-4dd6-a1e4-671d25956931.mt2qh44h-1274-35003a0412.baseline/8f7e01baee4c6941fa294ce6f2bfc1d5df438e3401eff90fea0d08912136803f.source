"""API 配置验证器与注册表。"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class ValidationResult:
    """API密钥验证结果"""
    valid: bool
    message: str
    service: str
    field: Optional[str] = None


@dataclass
class APIConfig:
    """API配置数据类"""
    service_name: str
    api_key: str
    api_secret: Optional[str] = None
    agent_id: Optional[str] = None
    base_url: str = ""
    rate_limit: int = 60
    monthly_quota: int = 10000
    cost_per_call: float = 0.0
    enabled: bool = True


class ServiceValidator(ABC):
    """服务配置验证器基类"""

    @property
    @abstractmethod
    def service_name(self) -> str:
        """服务名称"""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """服务显示名称"""
        pass

    @property
    @abstractmethod
    def default_base_url(self) -> str:
        """默认基础URL"""
        pass

    @property
    def required_fields(self) -> list:
        """必填字段列表"""
        return ["api_key"]

    def validate(self, config: Dict[str, Any]) -> ValidationResult:
        """验证配置。"""
        for field in self.required_fields:
            if field not in config or not config[field]:
                if field == "api_key" and self.allows_empty_api_key:
                    continue
                return ValidationResult(
                    valid=False,
                    message=f"缺少必填字段: {field}",
                    service=self.service_name,
                    field=field,
                )
        return self._validate_specific(config)

    @property
    def allows_empty_api_key(self) -> bool:
        """是否允许空API密钥"""
        return False

    def _validate_specific(self, config: Dict[str, Any]) -> ValidationResult:
        """服务特定验证（子类可重写）。"""
        return ValidationResult(
            valid=True,
            message="配置验证通过",
            service=self.service_name,
        )


class JuheValidator(ServiceValidator):
    """聚合数据API验证器"""

    @property
    def service_name(self) -> str:
        return "juhe"

    @property
    def display_name(self) -> str:
        return "聚合数据API"

    @property
    def default_base_url(self) -> str:
        return "http://apis.juhe.cn"

    def _validate_specific(self, config: Dict[str, Any]) -> ValidationResult:
        api_key = config.get("api_key", "")
        if api_key:
            if api_key.startswith("jina_"):
                return ValidationResult(
                    valid=False,
                    message="密钥格式错误：这看起来是Jina Reader的API密钥，请填入聚合数据的API密钥",
                    service=self.service_name,
                    field="api_key",
                )
            if len(api_key) != 32 or not all(
                c in "0123456789abcdefABCDEF" for c in api_key
            ):
                return ValidationResult(
                    valid=False,
                    message="密钥格式错误：聚合数据API密钥应为32位十六进制字符串",
                    service=self.service_name,
                    field="api_key",
                )
        return ValidationResult(
            valid=True,
            message="聚合数据API配置验证通过",
            service=self.service_name,
        )


class JinaValidator(ServiceValidator):
    """Jina Reader验证器"""

    @property
    def service_name(self) -> str:
        return "jina_reader"

    @property
    def display_name(self) -> str:
        return "Jina Reader"

    @property
    def default_base_url(self) -> str:
        return "https://r.jina.ai"

    @property
    def allows_empty_api_key(self) -> bool:
        return True

    def _validate_specific(self, config: Dict[str, Any]) -> ValidationResult:
        api_key = config.get("api_key", "")
        if api_key and not api_key.startswith("jina_"):
            return ValidationResult(
                valid=False,
                message="密钥格式提示：Jina Reader的API密钥通常以'jina_'开头",
                service=self.service_name,
                field="api_key",
            )
        return ValidationResult(
            valid=True,
            message="Jina Reader配置验证通过" + ("（免费版）" if not api_key else ""),
            service=self.service_name,
        )


class DifyValidator(ServiceValidator):
    """Dify AI验证器"""

    @property
    def service_name(self) -> str:
        return "dify"

    @property
    def display_name(self) -> str:
        return "Dify AI"

    @property
    def default_base_url(self) -> str:
        return "https://api.dify.ai/v1"

    @property
    def required_fields(self) -> list:
        return ["api_key"]

    def _validate_specific(self, config: Dict[str, Any]) -> ValidationResult:
        api_key = config.get("api_key", "")
        if not api_key:
            return ValidationResult(
                valid=False,
                message="Dify API密钥不能为空",
                service=self.service_name,
                field="api_key",
            )
        return ValidationResult(
            valid=True,
            message="Dify AI配置验证通过",
            service=self.service_name,
        )


class ValidatorRegistry:
    """验证器注册表"""

    _validators: Dict[str, ServiceValidator] = {}

    @classmethod
    def register(cls, validator: ServiceValidator) -> None:
        cls._validators[validator.service_name] = validator

    @classmethod
    def get(cls, service: str) -> Optional[ServiceValidator]:
        if service == "jina":
            service = "jina_reader"
        return cls._validators.get(service)

    @classmethod
    def get_all(cls) -> Dict[str, ServiceValidator]:
        return cls._validators.copy()

    @classmethod
    def get_service_names(cls) -> list:
        return list(cls._validators.keys())


ValidatorRegistry.register(JuheValidator())
ValidatorRegistry.register(JinaValidator())
ValidatorRegistry.register(DifyValidator())
