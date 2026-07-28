import os
import requests
from dotenv import load_dotenv

load_dotenv()

url = "https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong"
params = {
    "serviceKey": os.getenv("DATA_GO_KR_KEY"),
    "divId": "signguCd",
    "key": "11680",        # 서울 강남구
    "indsLclsCd": "I2",    # 음식점
    "numOfRows": 5,
    "pageNo": 1,
    "type": "json",
}

r = requests.get(url, params=params)
data = r.json()
print("결과:", data["header"]["resultMsg"], "/ 기준년월:", data["header"].get("stdrYm"))

items = data.get("body", {}).get("items", [])
print("총 개수:", data.get("body", {}).get("totalCount"))
for s in items:
    print("-", s["bizesId"], s["bizesNm"], "/", s["indsSclsNm"], "/", s["adongNm"])