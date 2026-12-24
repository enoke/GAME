"""What the buildings of the campus are used for, and how the rooms lie in those that people know.

The kinds are those of worldgen/indoors/programme.py. Uses come from the pages of the university and of its institutes.
"""

from __future__ import annotations

DORMITORIES = ("清齋", "儒齋", "學齋", "鴻齋", "碩齋", "新齋", "仁齋", "實齋", "信齋A", "信齋B", "信齋C", "禮齋", "義齋", "誠齋", "華齋", "善齋", "明齋", "平齋", "雅齋", "靜齋", "慧齋", "文齋")

# name: kind, or kind and what is special about it
USES: dict[str, str | tuple[str, dict]] = {
    **{name: "dormitory" for name in DORMITORIES},
    "第一綜合大樓: 行政大樓": "offices", "第二綜合大樓": "teaching", "第三綜合大樓": "teaching", "第四綜合大樓": "teaching", "創新育成中心": "incubator", "國立清華大學創新育成中心": "incubator",
    "科儀中心": "science", "工程一館": "engineering", "工程三館": "engineering", "材料科技館: 工程四館": "engineering", "材料實驗館": "engineering", "合金實驗館": "halls",
    "動機化學實驗室": "chemistry", "化學館": "chemistry", "化工館": "chemistry", "物理館": "science", "工科館": "engineering", "醫輔中心": "clinic",
    "加速器館": "science", "高能光電實驗室": "science", "同位素館": "science", "原子爐": "science", "生物科技館": "chemistry", "生醫工程與環境科學館": "chemistry", "生命科學一館": "chemistry", "生命科學二館": "chemistry",
    "綠色低碳能源大樓": "cleanroom", "清華實驗室": "chemistry", "台達館": "computing", "劉炯朗館": "computing",
    "教育館": "teaching", "人文社會館": "teaching", "台積館": "teaching", "竹師教育學院大樓": "teaching",
    "總圖書館": "library", "社團辦公室": "clubs", "蒙民偉樓": "clubs", "駐衛警察隊": "guard", "電工房": "plant", "藝術工坊": "arts", "陶藝教室": "arts", "宏亮美術館": "museum", "捷英文物館": "museum",
    "合勤演藝廳": "theatre", "大禮堂": "theatre", "名人堂": "museum", "小吃部": "canteen", "風雲樓": "canteen", "水木生活中心": "canteen", "實齋交誼廳": "clubs",
    "清華會館": "guesthouse", "第二招待所": "guesthouse", "莊敬樓": "flats", "自強樓": "flats",
    "桌球館": "sports", "校友體育館": "sports", "新體育館": "sports", "游泳池": "sports", "三合院": "house",
}
LABELS = {"第一綜合大樓: 行政大樓": "行政大樓", "材料科技館: 工程四館": "工程四館", "總圖書館": "旺宏館　總圖書館", "新體育館": "體育館", "游泳池": "千紫游泳館", "綠色低碳能源大樓": "李存敏館", "劉炯朗館": "資電館", "國立清華大學創新育成中心": "創新育成大樓", "竹師教育學院大樓": "竹師教育學院"}


def use(name: str, tags: dict) -> tuple[str, str, dict]:
    """Name for the player, kind and wishes for the plan of a building."""
    found = USES.get(name)
    if found is None:
        kind = "dormitory" if tags.get("building") == "dormitory" else "teaching"
        return name or "教職員宿舍", kind, {}
    kind, own = (found, {}) if isinstance(found, str) else found
    return LABELS.get(name, name), kind, own
