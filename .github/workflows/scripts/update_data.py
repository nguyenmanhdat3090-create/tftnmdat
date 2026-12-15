import json
import urllib.request
from datetime import datetime, timezone, timedelta

CDRAGON_TFT_VN = "https://raw.communitydragon.org/latest/cdragon/tft/vi_vn.json"
DDRAGON_VERSIONS = "https://ddragon.leagueoflegends.com/api/versions.json"
OUTPUT_FILE = "meta-data.json"

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_latest_patch():
    try:
        versions = fetch_json(DDRAGON_VERSIONS)
        if versions and len(versions) > 0:
            # Ví dụ: "16.24.1" -> lấy 2 số đầu hoặc giữ nguyên
            parts = versions[0].split(".")
            return f"{parts[0]}.{parts[1]}" if len(parts) >= 2 else versions[0]
    except Exception as e:
        print(f"Không lấy được version từ DDragon: {e}")
    return "19.1c"

def main():
    print("Đang tải dữ liệu ĐTCL mới nhất từ CommunityDragon...")
    vn_tz = timezone(timedelta(hours=7))
    now_str = datetime.now(vn_tz).strftime("%H:%M %d/%m/%Y (UTC+7)")
    patch_ver = get_latest_patch()

    # Đọc dữ liệu hiện có trong meta-data.json để giữ lại phần đội hình chuẩn & bàn cờ
    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            existing_data = json.load(f)
    except Exception:
        existing_data = {}

    live_units = []
    live_traits = []
    active_set_number = 19

    try:
        cdragon = fetch_json(CDRAGON_TFT_VN)
        sets = cdragon.get("sets", {})
        if sets:
            # Tự động lấy mùa mới nhất có trong dữ liệu CDragon
            latest_set_key = max(sets.keys(), key=lambda k: int(k) if str(k).isdigit() else 0)
            active_set_number = int(latest_set_key) if str(latest_set_key).isdigit() else 19
            set_data = sets[latest_set_key]

            # 1. Cập nhật danh sách Tướng từ CDragon
            for champ in set_data.get("champions", []):
                cost = champ.get("cost", 1)
                api_name = champ.get("apiName", "")
                name = champ.get("name", "")
                traits = champ.get("traits", [])
                # Lọc bỏ các unit triệu hồi/vật thể không có tộc hệ
                if not name or not traits or cost > 10:
                    continue
                icon_path = champ.get("tileIcon") or champ.get("icon") or ""
                icon_url = ""
                if icon_path:
                    clean_path = icon_path.lower().replace(".tex", ".png")
                    icon_url = f"https://raw.communitydragon.org/latest/game/{clean_path}"

                live_units.append({
                    "apiName": api_name,
                    "name": name,
                    "cost": cost,
                    "traits": traits,
                    "iconUrl": icon_url
                })

            # 2. Cập nhật danh sách Tộc/Hệ từ CDragon
            for trait in set_data.get("traits", []):
                t_name = trait.get("name", "")
                t_desc = trait.get("desc", "")
                effects = trait.get("effects", [])
                breakpoints = "/".join(str(e.get("minUnits")) for e in effects if e.get("minUnits"))
                if t_name:
                    live_traits.append({
                        "name": t_name,
                        "breakpoints": breakpoints or "Độc nhất",
                        "desc": t_desc
                    })
    except Exception as e:
        print(f"Cảnh báo khi lấy dữ liệu CDragon: {e}")

    # Gộp dữ liệu mới vào cấu trúc JSON xuất ra web
    output = {
        "meta": {
            "patch": patch_ver,
            "setNumber": active_set_number,
            "lastUpdated": now_str,
            "source": "CommunityDragon + MetaTFT Curated"
        },
        "liveUnits": live_units if live_units else existing_data.get("liveUnits", []),
        "liveTraits": live_traits if live_traits else existing_data.get("liveTraits", []),
        "comps": existing_data.get("comps", []),
        "encounters": existing_data.get("encounters", []),
        "unlocks": existing_data.get("unlocks", [])
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Hoàn tất cập nhật {OUTPUT_FILE} lúc {now_str} | Mùa {active_set_number} | Patch {patch_ver}")

if __name__ == "__main__":
    main()
