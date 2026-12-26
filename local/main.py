import sys
import logging
import shutil

from downloader import update_raw_data, download_current_week
from local_transformations import process_and_store_single_timeseries
from smard_pipeline.config import CATEGORIES, RAW_DATA_DIR
from smard_pipeline.transformations import merge_raw_data, combine_data
from smard_pipeline.logging_config import setup_logging, save_log_to_html

usage: str = """
USAGE:
    python main.py historical <category> <subcategory>
    python main.py historical <category> all
    python main.py historical combine
    pyhton main.py merge <category> <subcategory>
    python main.py merge <category> all
    python main.py current <category> <subcategory>
    python main.py current <category> all
    python main.py current combine
"""

setup_logging(level=logging.INFO)

if __name__ == '__main__':
    logger = logging.getLogger(__name__)
    
    match sys.argv[1]:
        case 'historical':
            if sys.argv[2] == 'combine':
                combine_data(sys.argv[1])
            else:
                category = sys.argv[2]
                subcategory = sys.argv[3]
                if subcategory == 'all':
                    for current_subcategory in CATEGORIES[category]:
                        update_raw_data(category, current_subcategory)
                else:
                    update_raw_data(category, subcategory)
        case 'current':
            if sys.argv[2] == 'combine':
                combine_data(sys.argv[1])
                process_and_store_single_timeseries(
                    'Marktpreis',
                    'Deutschland-Luxemburg'
                )
            else:
                category = sys.argv[2]
                subcategory = sys.argv[3]
                if subcategory == 'all':
                    for current_subcategory in CATEGORIES[category]:
                        if not CATEGORIES[category][current_subcategory]['daily_download']:
                            continue
                        download_current_week(category, current_subcategory)
                else:
                    download_current_week(category, subcategory)
        case 'merge':
            category = sys.argv[2]
            subcategory = sys.argv[3]
            if subcategory == 'all':
                for current_subcategory in CATEGORIES[category]:
                    merge_raw_data(category, current_subcategory)
            else:
                merge_raw_data(category, subcategory)
        case 'update':
            logger.info('Start updating the energy data.')
            PATH_TO_CURRENT_DATA = RAW_DATA_DIR / 'current_week'

            # Delete the old current data
            logger.info('Deleting current data...')
            if PATH_TO_CURRENT_DATA.exists() and PATH_TO_CURRENT_DATA.is_dir():
                shutil.rmtree(PATH_TO_CURRENT_DATA)
                logger.info(
                    'Data of the current week deleted.',
                    extra={"status": "success"}
                )
            else:
                logger.error('Folder with data of the current week does not exist.')

            # Start updating historical files
            logger.info('Start updating historical files...')

            for category in ['Stromerzeugung', 'Stromverbrauch']:
                for subcategory in CATEGORIES[category]:
                    update_raw_data(category, subcategory)
            update_raw_data('Marktpreis', 'Deutschland-Luxemburg')
            logger.info('All historical data are updated!', extra={'status': 'complete'})

            # Merge historical files
            logger.info('Mergeing historical data...')
            for category in ['Stromerzeugung', 'Stromverbrauch']:
                for subcategory in CATEGORIES[category]:
                    merge_raw_data(category, subcategory)
            merge_raw_data('Marktpreis', 'Deutschland-Luxemburg')
            logger.info('Merging of historical data completed!', extra={'status': 'complete'})

            # Combine historical data to one table
            logger.info('Start combing all historical data into one table.')
            combine_data('historical')
            logger.info('All historical data combined successfully.', extra={'status': 'success'})

            # Download the data of the current week.
            logger.info('Start downloading the data of the current week...')
            for category in ['Stromerzeugung', 'Stromverbrauch']:
                for subcategory in CATEGORIES[category]:
                    if not CATEGORIES[category][subcategory]['daily_download']:
                        continue
                    download_current_week(category, subcategory)
            download_current_week('Marktpreis', 'Deutschland-Luxemburg')
            logger.info('Current data downloaded!', extra={'status': 'success'})

            # Combine data of the current week to one table.
            logger.info('Start combining the data of the current week to one table...')
            combine_data('current')
            process_and_store_single_timeseries(
                'Marktpreis',
                'Deutschland-Luxemburg'
            )
            logger.info('All current data combined successfully.', extra={'status': 'success'})

        case _:
            print(usage)
            sys.exit(1)

    save_log_to_html('_'.join(sys.argv[1:]))
