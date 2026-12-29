"""本仓库自建的定制逻辑（上游没有这个文件，合并上游时不会冲突）。
由 update.py 在每次写入配置前调用：
- fix_lives_epg:  统一 lives 的 epg / ua / timeout / logo，移除 playerType，清理重复 epg
- add_extra_lives: 把 EXTRA_LIVES（index 分组）追加到 lives 末尾
修改直播参数只需改这个文件。"""

# ---- EPG：所有直播分组的节目单统一使用 diyp 查询式接口 ----
# {name} 会替换为频道名，{date} 替换为当天日期（diyp 查询式接口）
EPG_REPLACEMENT = "https://epg.cdn.loc.cc/?ch={name}&date={date}"
# 直播请求统一 UA（部分直播服务器按 UA 做白名单）与连接超时（秒）
LIVE_UA = "AptvPlayer-UA"
LIVE_TIMEOUT = 10
LIVE_LOGO = "https://gh-proxy.org/https://raw.githubusercontent.com/CCSH/IPTV/refs/heads/main/logo/{name}.png"

def fix_lives_epg(data):
    """统一修正配置中 lives 的每个直播分组：
    - epg 一律替换为 EPG_REPLACEMENT（已有可用地址的也统一，避免混用）
    - ua 一律设为 LIVE_UA，timeout 一律设为 LIVE_TIMEOUT，移除 playerType（跟随 App 设置）
    - 老格式 {group, channels:[...]} 条目：频道级 epg 删除，只保留分组级那一个
    - 支持 lives 为 list[dict] 或 {group: [...] } 两种常见结构
    """
    lives = data.get("lives")
    if not isinstance(lives, list):
        return
    for item in lives:
        if not isinstance(item, dict):
            continue
        item["epg"] = EPG_REPLACEMENT
        item["ua"] = LIVE_UA
        item["timeout"] = LIVE_TIMEOUT
        # 分组 logo：{name} 由 App 替换为分组名
        item["logo"] = LIVE_LOGO
        # 不指定播放器，跟随 App 全局设置
        item.pop("playerType", None)
        channels = item.get("channels")
        if isinstance(channels, list):
            for ch in channels:
                if isinstance(ch, dict) and "epg" in ch:
                    del ch["epg"]

# ---- 追加自建直播分组：iptv-org 全球频道索引，EPG 用 epg.cdn.loc.cc 查询接口 ----
EXTRA_LIVES = (
    {
        "name": "index",
        "type": 0,
        "url": "https://iptv-org.github.io/iptv/index.m3u",
        "epg": EPG_REPLACEMENT,
        "ua": LIVE_UA,
        "timeout": LIVE_TIMEOUT,
        "logo": LIVE_LOGO,
    },
    # 自建电台直播：Radio Browser 按票数前 500，group-title=流派、台名带国家前缀，无 EPG，带 tvg-logo
    {
        "name": "radio",
        "type": 0,
        "url": "https://gh-proxy.org/https://raw.githubusercontent.com/fukaixue/radio-playlists/main/radio-top500.m3u",
        "ua": LIVE_UA,
        "timeout": LIVE_TIMEOUT,
        "logo": LIVE_LOGO,
    },
)

def add_extra_lives(data):
    """把 EXTRA_LIVES 追加到配置的 lives 末尾（先剔除同名旧条目，保证自建分组始终位于末尾）。"""
    lives = data.get("lives")
    if not isinstance(lives, list):
        lives = []
    extra_names = {item["name"] for item in EXTRA_LIVES}
    # 先剔除已有同名分组，再统一追加到末尾，保证自建分组始终排在 lives 最后
    lives = [item for item in lives if not (isinstance(item, dict) and item.get("name") in extra_names)]
    for item in EXTRA_LIVES:
        lives.append(dict(item))
    data["lives"] = lives
