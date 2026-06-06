"""
ComplianceIQ — Database Seed Script
=====================================
Seeds the database with initial regulator data and a demo user.
Run: python -m scripts.seed_db
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database import async_session_factory, Base, engine
from backend.models.regulator import Regulator
from backend.models.user import User
from backend.utils.security import hash_password
from backend.utils.logging import logger


REGULATORS = [
    {
        "name": "Securities and Exchange Board of India",
        "code": "SEBI",
        "website_url": "https://www.sebi.gov.in",
        "circulars_url": "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecogniseFes=yes&doRecogniseFesId=19559",
        "description": "Regulator for securities market in India",
        "crawl_frequency_hours": 6,
    },
    {
        "name": "Reserve Bank of India",
        "code": "RBI",
        "website_url": "https://www.rbi.org.in",
        "circulars_url": "https://www.rbi.org.in/scripts/BS_ViewBullType.aspx?Id=0",
        "description": "Central banking institution of India",
        "crawl_frequency_hours": 6,
    },
    {
        "name": "Ministry of Corporate Affairs",
        "code": "MCA",
        "website_url": "https://www.mca.gov.in",
        "circulars_url": "https://www.mca.gov.in/Ministry/notification.html",
        "description": "Regulates corporate affairs and companies",
        "crawl_frequency_hours": 6,
    },
    {
        "name": "Goods and Services Tax / CBIC",
        "code": "GST",
        "website_url": "https://cbic-gst.gov.in",
        "circulars_url": "https://cbic-gst.gov.in/gst-circulars.html",
        "description": "GST Council and Central Board of Indirect Taxes",
        "crawl_frequency_hours": 6,
    },
    {
        "name": "Insurance Regulatory and Development Authority of India",
        "code": "IRDAI",
        "website_url": "https://www.irdai.gov.in",
        "circulars_url": "https://www.irdai.gov.in/en/home",
        "description": "Regulator for insurance sector in India",
        "crawl_frequency_hours": 6,
    },
    {
        "name": "Directorate General of Foreign Trade",
        "code": "DGFT",
        "website_url": "https://dgft.gov.in",
        "circulars_url": "https://dgft.gov.in/CP/?",
        "description": "Foreign trade policy and regulations",
        "crawl_frequency_hours": 12,
    },
    {
        "name": "Foreign Exchange Management Act / RBI",
        "code": "FEMA",
        "website_url": "https://www.rbi.org.in",
        "circulars_url": "https://www.rbi.org.in/scripts/BS_ViewFema.aspx",
        "description": "Foreign exchange regulations",
        "crawl_frequency_hours": 12,
    },
    {
        "name": "Central Board of Direct Taxes",
        "code": "CBDT",
        "website_url": "https://www.incometax.gov.in",
        "circulars_url": "https://www.incometax.gov.in/iec/foportal/",
        "description": "Direct tax regulations and circulars",
        "crawl_frequency_hours": 12,
    },
    {
        "name": "Central Board of Indirect Taxes and Customs",
        "code": "CBIC",
        "website_url": "https://www.cbic.gov.in",
        "circulars_url": "https://www.cbic.gov.in/",
        "description": "Customs and central excise regulations",
        "crawl_frequency_hours": 12,
    },
]


async def seed():
    """Seed the database with initial data."""
    logger.info("Creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        # Seed regulators
        logger.info("Seeding regulators...")
        for reg_data in REGULATORS:
            from sqlalchemy import select
            existing = await session.execute(
                select(Regulator).where(Regulator.code == reg_data["code"])
            )
            if not existing.scalar_one_or_none():
                regulator = Regulator(**reg_data)
                session.add(regulator)
                logger.info(f"  Added regulator: {reg_data['code']}")

        # Seed demo user
        logger.info("Creating demo user...")
        existing_user = await session.execute(
            select(User).where(User.email == "admin@complianceiq.in")
        )
        if not existing_user.scalar_one_or_none():
            user = User(
                email="admin@complianceiq.in",
                hashed_password=hash_password("admin123"),
                full_name="ComplianceIQ Admin",
                is_superuser=True,
            )
            session.add(user)
            logger.info("  Created admin user: admin@complianceiq.in / admin123")

        await session.commit()

    logger.info("✅ Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
