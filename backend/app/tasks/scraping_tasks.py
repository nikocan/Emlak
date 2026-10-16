from celery import shared_task
from loguru import logger
from app.core.database import SessionLocal
from app.services.scraper_service import ScraperService
import asyncio


@shared_task(name="app.tasks.scraping.scrape_city")
def scrape_city(
    city: str,
    district: str = None,
    listing_type: str = "sale",
    property_type: str = "apartment",
    max_pages: int = 3,
):
    """
    Celery task to scrape a specific city/district
    """
    logger.info(f"Starting scrape task for {city}/{district}")

    db = SessionLocal()
    scraper_service = ScraperService()

    try:
        # Run async scraping in sync context
        results = asyncio.run(
            scraper_service.scrape_all_sources(
                db=db,
                city=city,
                district=district,
                listing_type=listing_type,
                property_type=property_type,
                max_pages=max_pages,
            )
        )

        logger.info(f"Scrape task completed: {results}")
        return results

    except Exception as e:
        logger.error(f"Error in scrape task: {str(e)}")
        raise
    finally:
        db.close()


@shared_task(name="app.tasks.scraping.scrape_all_cities")
def scrape_all_cities():
    """
    Celery task to scrape all major Turkish cities
    Runs periodically via Celery Beat
    """
    logger.info("Starting periodic scrape for all major cities")

    # Major Turkish cities to scrape
    cities = [
        {"city": "istanbul", "districts": ["kadikoy", "besiktas", "sisli", "uskudar"]},
        {"city": "ankara", "districts": ["cankaya", "kecioren", "yenimahalle"]},
        {"city": "izmir", "districts": ["konak", "bornova", "karsiyaka"]},
        {"city": "antalya", "districts": ["muratpasa", "kepez"]},
        {"city": "bursa", "districts": ["osmangazi", "nilufer"]},
    ]

    total_results = {
        "total_scraped": 0,
        "total_new": 0,
        "total_updated": 0,
        "cities": {},
    }

    for city_data in cities:
        city = city_data["city"]
        districts = city_data.get("districts", [None])

        city_results = []

        for district in districts:
            try:
                # Trigger scraping for each district
                result = scrape_city.delay(
                    city=city,
                    district=district,
                    listing_type="sale",
                    property_type="apartment",
                    max_pages=2,
                )

                city_results.append(result)

            except Exception as e:
                logger.error(f"Error scheduling scrape for {city}/{district}: {str(e)}")

        total_results["cities"][city] = len(city_results)

    logger.info(f"Scheduled scraping for {len(cities)} cities")
    return total_results


@shared_task(name="app.tasks.scraping.update_property_details")
def update_property_details(property_id: int):
    """
    Task to fetch detailed information for a property
    """
    logger.info(f"Updating details for property {property_id}")

    db = SessionLocal()
    scraper_service = ScraperService()

    try:
        results = asyncio.run(scraper_service.scrape_property_details(db, property_id))
        logger.info(f"Updated property {property_id}")
        return results

    except Exception as e:
        logger.error(f"Error updating property {property_id}: {str(e)}")
        raise
    finally:
        db.close()


@shared_task(name="app.tasks.scraping.cleanup_old_listings")
def cleanup_old_listings(days: int = 30):
    """
    Task to mark old listings as inactive
    """
    from datetime import datetime, timedelta
    from app.models.property import Property

    logger.info(f"Cleaning up listings older than {days} days")

    db = SessionLocal()

    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Mark old listings as inactive
        updated = (
            db.query(Property)
            .filter(Property.scraped_at < cutoff_date, Property.is_active == True)
            .update({"is_active": False})
        )

        db.commit()

        logger.info(f"Marked {updated} old listings as inactive")
        return {"deactivated": updated}

    except Exception as e:
        logger.error(f"Error in cleanup task: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()
