#!/usr/bin/env python
"""
Script khởi động Hệ Thống Quản Lý Bãi Đỗ Xe
"""

import os
import sys
import logging
from pathlib import Path

# Thêm thư mục hiện tại vào Python path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

if __name__ == '__main__':
    logger.info("Starting Parking Lot Management System...")
    
    # Import Flask app
    from app import app as flask_app
    
    logger.info("=" * 50)
    logger.info("Server is running at: http://localhost:5000")
    logger.info("Admin setup: http://localhost:5000/admin/setup")
    logger.info("Dashboard: http://localhost:5000/dashboard")
    logger.info("=" * 50)
    
    # Run Flask server
    flask_app.run(
        debug=True,
        host='0.0.0.0',
        port=5000,
        use_reloader=False
    )
