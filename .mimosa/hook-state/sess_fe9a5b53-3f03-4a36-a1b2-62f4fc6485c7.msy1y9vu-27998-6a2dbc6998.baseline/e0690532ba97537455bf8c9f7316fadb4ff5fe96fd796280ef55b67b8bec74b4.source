"""可信 GEO 发布适配器接口。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Mapping, Protocol

from backend.models.geo_trusted_models import GEOAssetVersion


class PublisherAdapterError(RuntimeError):
    """发布适配器返回的可预期错误。"""


@dataclass(frozen=True, slots=True)
class PublicationReceipt:
    """外部渠道返回的最小可核验回执。"""

    platform_post_id: str | None = None
    publish_url: str | None = None
    provider_receipt_hash: str | None = None
    metadata: Mapping[str, str] | None = None


class PublisherAdapter(Protocol):
    """外部发布器的最小接口。"""

    def publish(
        self,
        asset_version: GEOAssetVersion,
        config_ref: str | None,
    ) -> PublicationReceipt | Mapping[str, str | None]:
        """执行一次外部发布。"""


def parse_publication_receipt(
    raw: PublicationReceipt | Mapping[str, str | None],
) -> PublicationReceipt:
    if isinstance(raw, PublicationReceipt):
        return raw
    receipt = raw.get("receipt")
    return PublicationReceipt(
        platform_post_id=raw.get("platform_post_id"),
        publish_url=raw.get("publish_url") or raw.get("url"),
        provider_receipt_hash=(
            raw.get("provider_receipt_hash")
            or (hashlib.sha256(str(receipt).encode("utf-8")).hexdigest() if receipt else None)
        ),
    )
