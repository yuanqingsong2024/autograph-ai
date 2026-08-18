import sys
import os
from fastapi import APIRouter

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

def verify_routers():
    print("Verifying backend.routers.config...")
    try:
        from backend.routers import config
        print("Successfully imported backend.routers.config")
        
        # Check routes
        routes = config.router.routes
        print(f"Total routes found: {len(routes)}")
        
        # Print some routes for verification
        # The aggregation structure means routes are nested or flattened depending on implementation
        # FastAPI include_router flattens them usually.
        
        paths = [r.path for r in routes]
        
        # Check for key prefixes
        # Note: Paths in config.router which is mounted at /api/configs (in main.py)
        # config.py router itself doesn't have /api/configs prefix in its own list unless defined there.
        # But sub-routers might have prefixes like /ai, /system.
        
        print("\nRegistered paths (relative to config router):")
        for p in paths:
            print(f"  {p}")
            
        required_patterns = [
            "/ai",
            "/ai/models",
            "/system-info",
            "/database-info",
            "/platform",
            "/config-types", 
            "/{config_type}"
        ]
        
        missing = []
        for pattern in required_patterns:
            if not any(pattern in p for p in paths):
                missing.append(pattern)
        
        if missing:
            print(f"\n❌ FAILED: Missing logic for: {missing}")
            # Note: paths might be /ai/models or Just /models if prefix was handled in include_router.
            # In config.py:
            # router.include_router(ai_router, prefix="/ai", tags=["AI Config"])
            # So paths should start with /ai
            sys.exit(1)
        else:
            print("\n✅ SUCCESS: All required route structure patterns found.")
            
    except ImportError as e:
        print(f"\n❌ FAILED to import: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ FAILED with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    verify_routers()
