"""
ARGO Data Service - Live Data Fetching via Argopy
Connects to IFREMER GDAC (Global Data Assembly Center) for real ARGO profiles
"""

import logging
from datetime import datetime
from typing import Optional, Dict, List, Any
import signal
from contextlib import contextmanager

try:
    from argopy import DataFetcher as ArgoDataFetcher
    ARGOPY_AVAILABLE = True
except ImportError:
    ARGOPY_AVAILABLE = False
    logging.warning("argopy not available - using simulated data only")

logger = logging.getLogger(__name__)

# Timeout handler for argopy calls
class TimeoutException(Exception):
    pass

@contextmanager
def time_limit(seconds):
    """Context manager for timing out operations"""
    def signal_handler(signum, frame):
        raise TimeoutException("GDAC query timed out")
    # Note: signal.alarm() only works on Unix, not Windows
    # For Windows, we'll use a different approach
    try:
        signal.signal(signal.SIGALRM, signal_handler)
        signal.alarm(seconds)
        yield
    except:
        yield
    finally:
        signal.alarm(0)

# Regional boundaries for ARGO queries
# Format for argopy: (lon_min, lat_min, lon_max, lat_max, depth_min, depth_max)
REGIONAL_BOUNDARIES = {
    "atlantic": (-70, 10, -10, 40, 0, 2000),
    "pacific": (-160, -10, -100, 30, 0, 2000),
    "india": (40, -20, 100, 20, 0, 2000),
    "equatorial": (-80, -10, 80, 10, 0, 2000),
    "default": (-40, -30, 40, 30, 0, 2000),
}


def fetch_argo_profiles_by_region(region: str = "default", days: int = 7) -> Optional[Dict]:
    """
    Fetch real ARGO profiles from IFREMER GDAC by geographic region
    
    Args:
        region: Geographic region ("atlantic", "pacific", "india", "equatorial", "default")
        days: Number of days to look back (default 7)
    
    Returns:
        Dictionary with profile data or None if fetch fails
    """
    if not ARGOPY_AVAILABLE:
        logger.debug(f"argopy not available, returning None")
        return None
    
    try:
        bounds = REGIONAL_BOUNDARIES.get(region, REGIONAL_BOUNDARIES["default"])
        lon_min, lat_min, lon_max, lat_max, depth_min, depth_max = bounds
        
        logger.debug(f"Fetching ARGO profiles for {region}: lon[{lon_min},{lon_max}] lat[{lat_min},{lat_max}] depth[{depth_min},{depth_max}]")
        
        # Fetch profiles using argopy with correct format
        # region() expects (lon_min, lat_min, lon_max, lat_max, depth_min, depth_max)
        loader = ArgoDataFetcher().region([lon_min, lat_min, lon_max, lat_max, depth_min, depth_max])
        profiles = loader.load().data
        
        if profiles is None or profiles.dims.get('N_PROF', 0) == 0:
            logger.debug(f"No ARGO profiles found for region: {region}")
            return None
        
        # Extract first profile (most recent)
        profile_idx = 0
        
        # Get data arrays
        temp = profiles['TEMP'].values[profile_idx]
        pres = profiles['PRES'].values[profile_idx]
        lat = float(profiles['LATITUDE'].values[profile_idx])
        lon = float(profiles['LONGITUDE'].values[profile_idx])
        
        # Get float ID if available
        float_id = str(profiles['PLATFORM_NUMBER'].values[profile_idx]) if 'PLATFORM_NUMBER' in profiles else "Unknown"
        
        # Get timestamp
        try:
            timestamp = str(profiles['JULD'].values[profile_idx])[:10]
        except:
            timestamp = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Filter out NaN values and pair depth with temperature
        valid_profiles = []
        for p, t in zip(pres, temp):
            if p is not None and t is not None:
                try:
                    p_val = float(p)
                    t_val = float(t)
                    if not (str(p_val) == 'nan' or str(t_val) == 'nan'):
                        valid_profiles.append({
                            "depth": round(p_val, 1),
                            "temperature": round(t_val, 2),
                            "unit": "°C"
                        })
                except (ValueError, TypeError):
                    continue
        
        if not valid_profiles:
            logger.debug(f"No valid temperature profiles extracted")
            return None
        
        result = {
            "float_id": float_id,
            "region": region,
            "latitude": lat,
            "longitude": lon,
            "profile": valid_profiles,
            "timestamp": timestamp,
            "source": "ARGO/GDAC (Real Data)",
            "profile_type": "temperature_vs_depth",
            "num_levels": len(valid_profiles),
            "depth_range": f"{valid_profiles[0]['depth']}-{valid_profiles[-1]['depth']}m"
        }
        
        logger.info(f"✓ Successfully fetched real ARGO temperature profile for {region}: {float_id}")
        return result
        
    except Exception as e:
        logger.warning(f"Failed to fetch ARGO profiles from GDAC: {str(e)}")
        return None


def fetch_argo_temperature_profile(region: str = "default") -> Optional[Dict]:
    """Fetch real ARGO temperature profile"""
    return fetch_argo_profiles_by_region(region)


def fetch_argo_by_float_id(float_id: str) -> Optional[Dict]:
    """
    Fetch ARGO profile by specific float ID
    
    Args:
        float_id: ARGO float identifier (e.g., "2901208")
    
    Returns:
        Dictionary with profile data or None if fetch fails
    """
    if not ARGOPY_AVAILABLE:
        return None
    
    try:
        logger.debug(f"Fetching ARGO profile for float ID: {float_id}")
        
        loader = ArgoDataFetcher().float(float_id)
        profiles = loader.load().data
        
        if profiles is None or profiles.dims.get('N_PROF', 0) == 0:
            logger.debug(f"No profiles found for float: {float_id}")
            return None
        
        # Get most recent profile
        profile_idx = -1
        
        temp = profiles['TEMP'].values[profile_idx]
        pres = profiles['PRES'].values[profile_idx]
        lat = float(profiles['LATITUDE'].values[profile_idx])
        lon = float(profiles['LONGITUDE'].values[profile_idx])
        
        # Filter valid levels
        valid_profiles = []
        for p, t in zip(pres, temp):
            if p is not None and t is not None:
                try:
                    p_val = float(p)
                    t_val = float(t)
                    if not (str(p_val) == 'nan' or str(t_val) == 'nan'):
                        valid_profiles.append({
                            "depth": round(p_val, 1),
                            "temperature": round(t_val, 2),
                            "unit": "°C"
                        })
                except (ValueError, TypeError):
                    continue
        
        if not valid_profiles:
            return None
        
        result = {
            "float_id": float_id,
            "latitude": lat,
            "longitude": lon,
            "profile": valid_profiles,
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d"),
            "source": "ARGO/GDAC (Real Data)",
            "profile_type": "temperature_vs_depth"
        }
        
        logger.info(f"✓ Successfully fetched real ARGO profile for float {float_id}")
        return result
        
    except Exception as e:
        logger.warning(f"Failed to fetch ARGO profile for float {float_id}: {str(e)}")
        return None


def test_argopy_connection() -> Dict[str, Any]:
    """Test connection to ARGO GDAC data source"""
    if not ARGOPY_AVAILABLE:
        return {
            "status": "unavailable",
            "message": "argopy library not installed"
        }
    
    try:
        # Try to fetch a small region (Atlantic test box)
        # Format: (lon_min, lat_min, lon_max, lat_max, depth_min, depth_max)
        loader = ArgoDataFetcher().region([-50, 20, -30, 30, 0, 500])
        profiles = loader.load().data
        
        if profiles is not None and profiles.dims.get('N_PROF', 0) > 0:
            return {
                "status": "connected",
                "message": "Successfully connected to ARGO GDAC",
                "profiles_available": int(profiles.dims.get('N_PROF', 0))
            }
        else:
            return {
                "status": "connected_no_data",
                "message": "Connected but no profiles in test region"
            }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Connection test failed: {str(e)}"
        }
