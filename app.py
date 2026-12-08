
import streamlit as st
import pandas as pd
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from streamlit_autorefresh import st_autorefresh


# ============================================================
# 基本設定
# ============================================================

st.set_page_config(
    page_title="LOL Counter",
    page_icon="⚔️",
    layout="centered"
)

# 請將這裡替換成 Google Sheets 發布的 CSV 網址
GOOGLE_SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSlQOy8essSX_03zrxNq-3_5A5dmUXc4lt7YdnORb2YWsovtJouGsqZQJdfKMd9kQ/pub?output=csv"

# 自動更新間隔（秒）
AUTO_REFRESH_SECONDS = 60

# 快取時間（秒），略短於自動更新間隔
CACHE_TTL_SECONDS = 50

# 常用英雄置頂順序
FAVORITE_CHAMPIONS = [
    "約瑞科",
    "墨菲特",
    "蓋倫",
    "納瑟斯",
    "科加斯",
    "雷尼克頓"
]


# ============================================================
# Google Sheets 資料讀取
# ============================================================

@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def load_google_sheet():

    df = pd.read_csv(
        GOOGLE_SHEET_CSV_URL,
        header=None,
        usecols=[0, 1, 2],
        dtype=str
    )

    df = df.fillna("")

    # 移除 A 欄空白資料
    df = df[
        df[0].astype(str).str.strip() != ""
    ].reset_index(drop=True)

    sync_time = datetime.now(
        ZoneInfo("Asia/Taipei")
    ).strftime("%Y-%m-%d %H:%M:%S")

    return df, sync_time


# ============================================================
# 英雄名稱處理
# ============================================================

def normalize_champion(name):

    """
    忽略英雄名稱前方的 * 符號，
    但顯示時仍保留原始名稱。
    """

    return str(name).strip().lstrip("*").strip()


def get_champion_options(df):

    champions = []

    for name in df[0].tolist():

        name = str(name).strip()

        if name and name not in champions:
            champions.append(name)

    # 建立不區分 * 符號的查找表
    champion_lookup = {
        normalize_champion(name): name
        for name in champions
    }

    # 常用英雄置頂
    favorites = []

    for favorite in FAVORITE_CHAMPIONS:

        normalized = normalize_champion(favorite)

        if normalized in champion_lookup:

            actual_name = champion_lookup[normalized]

            if actual_name not in favorites:
                favorites.append(actual_name)

    # 其他英雄維持 Google Sheets 原本順序
    others = [
        name
        for name in champions
        if name not in favorites
    ]

    return favorites + others


# ============================================================
# Counter 字串解析
# ============================================================

def parse_counter(counter_text):

    """
    支援以下分隔符號：
    空白、逗號、頓號、分號、換行。
    """

    if pd.isna(counter_text):
        return []

    text = str(counter_text).strip()

    if not text:
        return []

    items = re.split(
        r"[\s,，、;；]+",
        text
    )

    result = []

    for item in items:

        item = item.strip()

        if item and item not in result:
            result.append(item)

    return result


# ============================================================
# 查詢英雄資料
# ============================================================

def find_champion_in_excel(df, champion_name):

    target = normalize_champion(champion_name)

    matched_rows = []

    for _, row in df.iterrows():

        current_name = str(row[0]).strip()

        if normalize_champion(current_name) == target:
            matched_rows.append(row)

    return matched_rows


def get_counter_list(df, champion_name):

    rows = find_champion_in_excel(
        df,
        champion_name
    )

    result = []

    for row in rows:

        counters = parse_counter(row[1])

        for counter in counters:

            if counter not in result:
                result.append(counter)

    return result


def get_counter_description(df, champion_name):

    rows = find_champion_in_excel(
        df,
        champion_name
    )

    descriptions = []

    for row in rows:

        description = str(row[2]).strip()

        if description and description not in descriptions:
            descriptions.append(description)

    return descriptions


# ============================================================
# Session State
# ============================================================

if "selected_counter" not in st.session_state:
    st.session_state.selected_counter = None

if "selected_champion" not in st.session_state:
    st.session_state.selected_champion = None

if "last_successful_df" not in st.session_state:
    st.session_state.last_successful_df = None

if "last_sync_time" not in st.session_state:
    st.session_state.last_sync_time = None


# ============================================================
# 自動更新
# ============================================================

st_autorefresh(
    interval=AUTO_REFRESH_SECONDS * 1000,
    limit=None,
    key="lol_counter_auto_refresh"
)


# ============================================================
# 載入資料
# ============================================================

try:

    if (
        not GOOGLE_SHEET_CSV_URL
        or GOOGLE_SHEET_CSV_URL.startswith("請貼上")
    ):
        raise ValueError("尚未設定 Google Sheets CSV 網址")

    df, sync_time = load_google_sheet()

    st.session_state.last_successful_df = df
    st.session_state.last_sync_time = sync_time

    data_loaded = True

except Exception as e:

    data_loaded = False

    if st.session_state.last_successful_df is not None:

        df = st.session_state.last_successful_df

        st.warning(
            "Google Sheets 同步失敗，目前暫時使用上一次成功載入的資料。"
        )

    else:

        st.error(
            f"無法讀取 Google Sheets：{e}"
        )

        st.info(
            "請確認 CSV 網址正確，且 Google Sheets 已經發布為 CSV。"
        )

        st.stop()


# ============================================================
# 網頁標題
# ============================================================

st.title("⚔️ LOL Counter")

st.caption(
    "英雄 Counter 查詢工具"
)

if st.session_state.last_sync_time:

    st.caption(
        f"資料最後同步時間：{st.session_state.last_sync_time}"
    )

st.divider()


# ============================================================
# 第一層：選擇英雄
# ============================================================

champion_options = get_champion_options(df)

if not champion_options:

    st.error("Google Sheets 中沒有可用的英雄資料。")
    st.stop()


def on_champion_change():

    st.session_state.selected_counter = None


selected_champion = st.selectbox(
    "選擇英雄",
    champion_options,
    key="selected_champion",
    on_change=on_champion_change
)


# ============================================================
# 第二層：顯示 Counter 按鈕
# ============================================================

counter_list = get_counter_list(
    df,
    selected_champion
)

st.subheader(
    f"{selected_champion} 的 Counter"
)

if counter_list:

    # 每列顯示兩個按鈕
    columns = st.columns(2)

    for index, counter in enumerate(counter_list):

        column = columns[index % 2]

        with column:

            if st.button(
                counter,
                key=f"counter_{normalize_champion(selected_champion)}_{index}_{counter}",
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.selected_counter == counter
                    else "secondary"
                )
            ):

                st.session_state.selected_counter = counter

                st.rerun()

else:

    st.info("目前沒有設定 Counter 資料。")


# ============================================================
# 第三層：顯示 Counter 英雄資料
# ============================================================

selected_counter = st.session_state.selected_counter

if selected_counter:

    st.divider()

    st.subheader(
        f"⚔️ {selected_counter}"
    )

    # 顯示該英雄自己的 Counter
    second_counter_list = get_counter_list(
        df,
        selected_counter
    )

    if second_counter_list:

        st.markdown("**Counter 英雄：**")

        st.write(
            "、".join(second_counter_list)
        )

    else:

        st.info("目前沒有設定此英雄的 Counter 資料。")

    # 顯示 C 欄說明
    descriptions = get_counter_description(
        df,
        selected_counter
    )

    if descriptions:

        st.markdown("**對線說明：**")

        for description in descriptions:

            st.markdown(description)


# ============================================================
# 頁尾
# ============================================================

st.divider()

st.caption(
    f"資料每 {AUTO_REFRESH_SECONDS} 秒自動更新一次"
)
