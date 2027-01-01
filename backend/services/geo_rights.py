"""Project delivery policies. The plan comes from the database, never a request."""
import base64
import binascii
from io import BytesIO

from fastapi import HTTPException
from pydantic import BaseModel, Field

from backend.models.organization_models import Organization, OrganizationMember
from backend.services.billing.pricing_service import get_pricing_service
from backend.services.org_context import _normalize_plan

FEATURES = ("white_label", "api_access", "batch_generation")


def rights(db, campaign):
    member = db.query(OrganizationMember).filter_by(user_id=campaign.user_id).order_by(
        OrganizationMember.joined_at, OrganizationMember.id,
    ).first()
    org = db.get(Organization, member.organization_id) if member else None
    plan = _normalize_plan(org.plan) if org else "free"
    spec = get_pricing_service().get_plan(plan)
    manage = bool(org and member.role in ("owner", "admin"))
    return {
        "plan": plan, "org_id": org.id if org else None,
        **{key: bool(spec["capabilities"].get(key) and
                     (manage or key == "batch_generation" and member and member.role == "member"))
           for key in FEATURES},
    }


def require(db, campaign, feature):
    current = rights(db, campaign)
    if not current[feature]:
        raise HTTPException(403, "当前套餐或成员角色不允许此操作")
    return current


def lock_org(db, org_id):
    query = db.query(Organization).filter_by(id=org_id)
    if db.get_bind().dialect.name == "sqlite":
        query.update({Organization.plan: Organization.plan}, synchronize_session=False)
    return query.populate_existing().with_for_update().one()


class Branding(BaseModel):
    publisher: str = Field(min_length=1, max_length=80)
    footer: str = Field(default="", max_length=160)
    color: str = Field(default="#075c5a", pattern=r"^#[0-9a-fA-F]{6}$")
    logo: str = Field(default="", max_length=180000)

    def clean(self, org_id):
        from PIL import Image

        publisher = self.publisher.strip()
        if not publisher:
            raise HTTPException(422, "请填写出品方")
        logo = ""
        if self.logo:
            try:
                raw = base64.b64decode(self.logo, validate=True)
                if len(raw) > 131072:
                    raise ValueError
                with Image.open(BytesIO(raw), formats=["PNG"]) as img:
                    if max(img.size) > 1024 or img.is_animated:
                        raise ValueError
                    out = BytesIO()
                    pixels = img.convert("RGBA")
                    pixels.info.clear()
                    pixels.save(out, format="PNG")
                    if len(out.getvalue()) > 131072:
                        raise ValueError
                    logo = base64.b64encode(out.getvalue()).decode("ascii")
            except (binascii.Error, ValueError, OSError, SyntaxError, Image.DecompressionBombError):
                raise HTTPException(422, "请使用不超过 1024 像素、128 KiB 的静态 PNG")
        return dict(org_id=org_id, publisher=publisher, footer=self.footer.strip(), color=self.color, logo=logo)


def active_branding(db, campaign):
    branding = campaign.report_branding if campaign else None
    if branding:
        current = rights(db, campaign)
        if current["white_label"] and branding["org_id"] == current["org_id"]:
            return branding
    return None
