import json
import sys
import os

INPUT_FILE  = "input.txt"
OUTPUT_FILE = "tonight-events.json"

def main():
    # ১. ফাইল আছে কিনা চেক
    if not os.path.exists(INPUT_FILE):
        print(f"❌ '{INPUT_FILE}' পাওয়া যায়নি। ফাইলটা rename করে '{INPUT_FILE}' করুন।")
        sys.exit(1)

    # ২. পড়ুন
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        raw = f.read().strip()

    # ৩. JSON অংশ আলাদা করুন (সামনে/পেছনে অপ্রয়োজনীয় টেক্সট থাকলে)
    start = raw.find("{")
    end   = raw.rfind("}")
    if start == -1 or end == -1:
        print("❌ ফাইলে কোনো JSON object পাওয়া যায়নি।")
        sys.exit(1)
    raw = raw[start:end + 1]

    # ৪. পার্স করুন
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"❌ JSON পার্স এরর: {e}")
        sys.exit(1)

    # ৫. সুন্দরভাবে সেভ
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ৬. ভ্যালিডেশন
    for key in ("live", "upcoming", "recent"):
        if key not in data:
            print(f"⚠️ '{key}' key পাওয়া যায়নি।")

    # ৭. সারসংক্ষেপ
    print("✅ Valid JSON saved:", OUTPUT_FILE)
    print(f"   Live     : {data.get('liveCount', len(data.get('live', [])))}")
    print(f"   Upcoming : {data.get('upcomingCount', len(data.get('upcoming', [])))}")
    print(f"   Recent   : {data.get('recentCount', len(data.get('recent', [])))}")
    print(f"   Total    : {data.get('count', '?')}")

if __name__ == "__main__":
    main()
