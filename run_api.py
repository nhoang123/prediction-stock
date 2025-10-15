"""
API Runner - Script để chạy FastAPI server
"""

import uvicorn
import argparse
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.api.config import get_settings


def main():
    """Main function để chạy API server"""
    parser = argparse.ArgumentParser(description="Vietnamese Stock Analysis API Server")
    
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="Host address to bind to"
    )
    
    parser.add_argument(
        "--port", 
        type=int,
        default=None,
        help="Port to bind to"
    )
    
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload on code changes"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode"
    )
    
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of worker processes"
    )
    
    parser.add_argument(
        "--env",
        type=str,
        choices=["development", "production", "test"],
        default="development",
        help="Environment to run in"
    )
    
    args = parser.parse_args()
    
    # Set environment
    os.environ["ENVIRONMENT"] = args.env
    
    # Load settings
    settings = get_settings()
    
    # Override settings with command line args
    host = args.host or settings.host
    port = args.port or settings.port
    reload = args.reload or settings.reload
    debug = args.debug or settings.debug
    workers = args.workers or settings.workers
    
    print("🚀 Starting Vietnamese Stock Analysis API Server...")
    print(f"📍 Environment: {args.env}")
    print(f"🌐 Host: {host}")
    print(f"🔌 Port: {port}")
    print(f"🔄 Reload: {reload}")
    print(f"🐛 Debug: {debug}")
    print(f"👥 Workers: {workers}")
    print(f"📊 API Documentation: http://{host}:{port}/docs")
    print("=" * 50)
    
    try:
        if workers > 1 and not reload:
            # Production mode with multiple workers
            uvicorn.run(
                "src.api.main:app",
                host=host,
                port=port,
                workers=workers,
                log_level=settings.log_level.lower(),
                access_log=True
            )
        else:
            # Development mode or single worker
            uvicorn.run(
                "src.api.main:app",
                host=host,
                port=port,
                reload=reload,
                debug=debug,
                log_level=settings.log_level.lower(),
                access_log=True
            )
            
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()