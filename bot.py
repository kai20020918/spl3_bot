import discord
from discord.ext import commands
import aiohttp  # 非同期HTTPリクエスト用
import os
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta

# =========================
# 1. 環境変数読み込み
# =========================
load_dotenv()
TOKEN = os.getenv("DISCORD_BOT_TOKEN")

# =========================
# 2. Bot設定
# =========================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="/", intents=intents)

# =========================
# 3. API URL
# =========================
API_URL = "https://splatoon3.ink/data/schedules.json"

# =========================
# 4. スケジュール取得（完全非同期版）
# =========================
JST = timezone(timedelta(hours=9))

async def get_open_schedule():
    # 日本語で取得するためのヘッダー
    headers = {"Accept-Language": "ja-JP"}
    
    try:
        async with aiohttp.ClientSession() as session:
            # ヘッダーを付けてリクエスト
            async with session.get(API_URL, headers=headers) as response:
                if response.status != 200:
                    return None
                data = await response.json()
        
        nodes = data.get('data', {}).get('bankaraSchedules', {}).get('nodes', [])
        
        target_setting = None
        start_time_str = "??:??"

        for node in nodes:
            settings = node.get('bankaraMatchSettings')
            if settings is None:
                continue
                
            for s in settings:
                if s.get('bankaraMode') == 'OPEN':
                    target_setting = s
                    # 開始時刻をJSTに変換
                    start_iso = node.get('startTime', '').replace('Z', '+00:00')
                    if start_iso:
                        # UTCとして読み込んでからJSTに変換
                        utc_dt = datetime.fromisoformat(start_iso)
                        jst_dt = utc_dt.astimezone(JST)
                        start_time_str = jst_dt.strftime("%H:%M")
                    break
            
            if target_setting:
                break

        if not target_setting:
            return {"error": "オープンマッチのスケジュールが見つかりませんでした。"}

        # 日本語の名称を抽出
        rule_name = target_setting.get('vsRule', {}).get('name', '不明')
        stages = [stage.get('name', '不明') for stage in target_setting.get('vsStages', [])]
        
        return {
            "rule": rule_name,
            "stages": " / ".join(stages),
            "time": start_time_str
        }
    except Exception as e:
        print(f"⚠️ 詳細エラー: {e}")
        return None
# 5. 起動イベント
# =========================
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    print("🚀 Bot is ready!")

# =========================
# 6. 募集コマンド
# =========================
@bot.command(name="オープン")
async def open_recruit(ctx, num: int = 3):
    # 非同期関数なので await が必要
    info = await get_open_schedule()

    if info and "error" in info:
        await ctx.send(f"ℹ️ {info['error']}")
    elif info:
        embed = discord.Embed(
            title="🦑 スプラ3 オープン募集",
            description=f"**{info['time']}～** のスケジュール",
            color=0x19D719
        )

        embed.add_field(
            name="🏆 ルール",
            value=f"```{info['rule']}```",
            inline=False
        )

        embed.add_field(
            name="🗺️ ステージ",
            value=f"```{info['stages']}```",
            inline=False
        )

        # num 引数を使って「あと何人」を可変に
        embed.set_footer(text=f"誰でも参加OK！ @everyone あと{num}人")

        await ctx.send(embed=embed)
    else:
        await ctx.send("⚠️ スケジュール取得に失敗しました。")

# =========================
# 7. Bot起動
# =========================
if __name__ == "__main__":
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("❌ DISCORD_BOT_TOKEN が設定されていません。")