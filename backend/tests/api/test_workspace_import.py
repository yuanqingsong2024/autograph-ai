import pytest
from pydantic import ValidationError
from fastapi import HTTPException

from backend.routers.workspace_import import (
    GEOImportData,
    MergeRequest,
    SEOImportData,
    get_latest_seo_analysis,
    merge_seo_geo_content,
)


@pytest.mark.asyncio
async def test_merge_rejects_request_without_analysis_data():
    with pytest.raises(ValidationError) as exc:
        MergeRequest()
    assert "至少提供一个" in str(exc.value)


@pytest.mark.asyncio
async def test_merge_deduplicates_keywords_in_stable_order_and_ignores_blank_entities():
    response = await merge_seo_geo_content(
        MergeRequest(
            seo_data=SEOImportData(keywords=["alpha", "beta", "alpha"]),
            geo_data=GEOImportData(entities=[{"name": "beta"}, {"name": " gamma "}, {"name": ""}]),
            original_content="original",
        ),
        {"id": 1},
    )
    assert response.data["keywords"] == ["alpha", "beta", "gamma"]


@pytest.mark.asyncio
async def test_retrieval_without_persistence_contract_returns_501():
    with pytest.raises(HTTPException) as exc:
        await get_latest_seo_analysis({"id": 1})
    assert exc.value.status_code == 501
    assert "持久化" in exc.value.detail
