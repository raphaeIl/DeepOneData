"""
DeepOne Data Downloader
Downloads game data tables from DeepOne API

Master data endpoints don't require authentication and can be accessed directly.
Responses are in msgpack binary format.

Usage:
    python deepone_data_downloader.py
    
Requirements:
    pip install msgpack
"""

import requests
import json
import os
from datetime import datetime
import urllib3
import msgpack

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ============================================
# ENDPOINT MAPPING
# ============================================
# Maps MD5 key names to actual API paths
# Pattern: getMasterXxxData -> xxx/getMasterData (lowercase first part)
# Special cases handled separately

ENDPOINT_MAPPING = {
    # Boost
    "getMasterBoostData": "boost/getMasterData",
    
    # Campaign
    "getMasterCampaignData": "campaign/getMasterData",
    
    # Character data (split into multiple endpoints)
    "getMasterCharacterTextData": "character/getMasterTextData",
    "getMasterCharacterTextData2": "character/getMasterTextData2",
    "getMasterCharacterTextData3": "character/getMasterTextData3",
    "getMasterCharacterTextData4": "character/getMasterTextData4",
    "getMasterCharacterTextData5": "character/getMasterTextData5",
    "getMasterCharacterAbilityEffectData": "character/getMasterAbilityEffectData",
    "getMasterCharacterAbilityEffectData2": "character/getMasterAbilityEffectData2",
    "getMasterCharacterAbilityEffectData3": "character/getMasterAbilityEffectData3",
    "getMasterCharacterAbilityEffectData4": "character/getMasterAbilityEffectData4",
    "getMasterCharacterAbilityEffectData5": "character/getMasterAbilityEffectData5",
    "getMasterCharacterAbilityEffectData6": "character/getMasterAbilityEffectData6",
    "getMasterCharacterSkillEffectData": "character/getMasterSkillEffectData",
    "getMasterCharacterSkillEffectData2": "character/getMasterSkillEffectData2",
    "getMasterCharacterLinkData": "character/getMasterLinkData",
    "getMasterCharacterMainData": "character/getMasterMainData",
    "getMasterCharacterSkillData": "character/getMasterSkillData",
    "getMasterCharacterEvolutionData": "character/getMasterEvolutionData",
    
    # Equipment
    "getMasterEquipmentEffectData": "equipment/getMasterEffectData",
    "getMasterEquipmentEffectData2": "equipment/getMasterEffectData2",
    
    # Item
    "getMasterItemSetData": "item/getMasterSetData",
    "getMasterItemSetData2": "item/getMasterSetData2",
    
    # Mission
    "getMasterMissionDetailData": "mission/getMasterDetailData",
    "getMasterMissionDetailData2": "mission/getMasterDetailData2",
    "getMasterMissionDetailData3": "mission/getMasterDetailData3",
    "getMasterMissionDetailData4": "mission/getMasterDetailData4",
    
    # Quest
    "getMasterQuestDropData": "quest/getMasterDropData",
    "getMasterQuestDropData2": "quest/getMasterDropData2",
    "getMasterQuestDropData3": "quest/getMasterDropData3",
    "getMasterQuestDropData4": "quest/getMasterDropData4",
    "getMasterQuestDropData5": "quest/getMasterDropData5",
    "getMasterQuestDropData6": "quest/getMasterDropData6",
    "getMasterQuestEventPointData": "quest/getMasterEventPointData",
    "getMasterQuestStageData": "quest/getMasterStageData",
    "getMasterQuestStageData2": "quest/getMasterStageData2",
    "getMasterQuestStageData3": "quest/getMasterStageData3",
    
    # Exchange
    "getMasterExchangePointDetailData": "shop/getMasterExchangePointDetailData",
    "getMasterExchangeItemDetailData": "shop/getMasterExchangeItemDetailData",
    "getMasterExchangeItemDetailData2": "shop/getMasterExchangeItemDetailData2",
    
    # My Page News
    "getMasterMyPageNewsData": "myPage/getMasterNewsData",
    "getMasterMyPageNewsData2": "myPage/getMasterNewsData2",
    
    # Payment
    "payment/getMasterData": "payment/getMasterData",
    
    # Sound
    "getMasterSoundData": "sound/getMasterData",
    
    # Login
    "getMasterLoginPackData": "loginPack/getMasterData",
    "getMasterLoginBonusData": "loginBonus/getMasterData",
    
    # Cabin Mission
    "getMasterCabinMissionData": "cabin/getMasterMissionData",
    
    # Linear Mission
    "getMasterLinearMissionData": "linearMission/getMasterData",
    
    # Minigame
    "getMasterMinigameData": "minigame/getMasterData",
    
    # Present
    "getMasterPresentData": "present/getMasterData",
    
    # Mission (main)
    "getMasterMissionData": "mission/getMasterData",
    
    # Raid
    "getMasterRaidData": "raid/getMasterData",
    
    # Room
    "getMasterRoomData": "room/getMasterData",
    
    # User
    "getMasterUserData": "user/getMasterData",
    
    # Memorial
    "getMasterMemorialData": "memorial/getMasterData",
    
    # Event
    "getMasterEventData": "event/getMasterData",
    
    # Quest (main)
    "getMasterQuestData": "quest/getMasterData",
    
    # Race
    "getMasterRaceData": "race/getMasterData",
    
    # Story
    "getMasterStoryData": "story/getMasterData",
}


# ============================================
# DATA DOWNLOAD FUNCTIONS
# ============================================

BASE_URL = "https://prod-web-r.tc.deepone-online.com/deep-one/api"


def get_md5_data():
    """
    Download MD5 hash data for all master data tables.
    
    Returns a dictionary where:
    - Keys are endpoint names (e.g., "getMasterBoostData")
    - Values are MD5 hashes used as version parameters
        
    Returns:
        dict: Dictionary mapping endpoint names to MD5 hashes, or None on failure
    """
    print("Fetching MD5 manifest...")
    
    url = f"{BASE_URL}/version/getMd5Data"
    
    try:
        response = requests.get(url, verify=False, timeout=30)
        response.raise_for_status()
        
        # Try JSON first, fall back to msgpack
        content_type = response.headers.get('content-type', '')
        if 'json' in content_type:
            md5_data = response.json()
        else:
            # Decode msgpack binary response
            md5_data = msgpack.unpackb(response.content, raw=False)
        
        print(f"Retrieved manifest for {len(md5_data)} endpoints")
        return md5_data
        
    except Exception as e:
        print(f"ERROR: Failed to retrieve MD5 manifest: {e}")
        return None


def download_master_data(endpoint_name, md5_hash, output_dir="Tables"):
    """
    Download a single master data table.
    
    Args:
        endpoint_name: Name from MD5 data (e.g., "getMasterBoostData")
        md5_hash: MD5 hash to use as version parameter
        output_dir: Directory to save files
        
    Returns:
        bool: True if successful, False otherwise
    """
    # Get the API path from mapping
    api_path = ENDPOINT_MAPPING.get(endpoint_name)
    
    if not api_path:
        print(f"SKIP: No mapping found for {endpoint_name}")
        return False
    
    # Construct full URL with MD5 parameter
    url = f"{BASE_URL}/{api_path}?v={md5_hash}"
    
    print(f"Downloading {endpoint_name}...")
    
    try:
        # Make the request
        response = requests.get(url, verify=False, timeout=30)
        response.raise_for_status()
        
        # Decode msgpack binary response
        data = msgpack.unpackb(response.content, raw=False)
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Save to file with endpoint name
        filename = f"{endpoint_name}.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"ERROR: Request failed for {endpoint_name}: {e}")
        return False
    except Exception as e:
        print(f"ERROR: Failed to process {endpoint_name}: {e}")
        return False


def download_all_master_data(output_dir="Tables"):
    """
    Download all master data tables.
    
    Args:
        output_dir: Directory to save files (default: "output")
        
    Returns:
        dict: Statistics about the download (total, successful, failed)
    """
    print("\nStarting master data download...")
    
    # Get MD5 manifest
    md5_data = get_md5_data()
    
    if not md5_data:
        return {"total": 0, "successful": 0, "failed": 0, "skipped": 0}
    
    # Download statistics
    stats = {
        "total": len(md5_data),
        "successful": 0,
        "failed": 0,
        "skipped": 0
    }
    
    # Download each table
    for endpoint_name, md5_hash in md5_data.items():
        if download_master_data(endpoint_name, md5_hash, output_dir):
            stats["successful"] += 1
        else:
            if endpoint_name not in ENDPOINT_MAPPING:
                stats["skipped"] += 1
            else:
                stats["failed"] += 1
    
    # Print summary
    print(f"\nDownload complete!")
    print(f"Total: {stats['total']} | Successful: {stats['successful']} | Failed: {stats['failed']} | Skipped: {stats['skipped']}")
    print(f"Files saved to: {output_dir}/")
    
    return stats


# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == "__main__":
    print("DeepOne Master Data Downloader")
    print("Downloading game data tables (no authentication required)\n")
    
    # Download all master data tables
    stats = download_all_master_data(output_dir="Tables")
    
    if stats["successful"] > 0:
        print(f"\nSuccessfully downloaded {stats['successful']} tables!")
    else:
        print("\nERROR: No data was downloaded")
        exit(1)

