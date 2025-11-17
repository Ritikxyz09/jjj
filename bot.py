import asyncio
import os
import subprocess
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

TOKEN = "8209871017:AAFeSfWiNt9GxP-UxFhRPF7oLK1dKXXIp_k"
OWNER_ID = 6437994839

bot = Bot(token=TOKEN)
dp = Dispatcher()

running_processes = {}
process_inputs = {}

def main_menu():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Run Python File", callback_data="run_py")],
        [InlineKeyboardButton(text="🛑 Kill My Python", callback_data="kill_my")],
        [InlineKeyboardButton(text="🔥 Kill All (Owner)", callback_data="kill_all")],
        [InlineKeyboardButton(text="🆘 Help Menu", callback_data="help")]
    ])
    return kb


async def auto_kill(process: subprocess.Popen, user_id: int):
    await asyncio.sleep(300)
    try: process.kill()
    except: pass
    running_processes.pop(user_id, None)
    process_inputs.pop(user_id, None)
    await bot.send_message(user_id, "⏳ 5 मिनट पूरे — Python बंद कर दिया गया ✓")


@dp.message(Command("start"))
async def start_cmd(message: Message):
    await message.answer("👋 Welcome! नीचे Menu से चुनें:", reply_markup=main_menu())


@dp.callback_query()
async def callback_handler(call):
    uid = call.from_user.id

    if call.data == "run_py":
        await call.message.answer("📁 .py फ़ाइल भेजो — मैं चला दूँगा!")

    elif call.data == "kill_my":
        if uid not in running_processes:
            return await call.message.answer("❌ कोई Python नहीं चल रहा!")
        try: running_processes[uid].kill()
        except: pass
        running_processes.pop(uid, None)
        process_inputs.pop(uid, None)
        await call.message.answer("🛑 आपका Python kill कर दिया गया ✓")

    elif call.data == "kill_all":
        if uid != OWNER_ID:
            return await call.message.answer("❌ यह सिर्फ OWNER कर सकता है!")

        for user, process in list(running_processes.items()):
            try: process.kill()
            except: pass
            running_processes.pop(user, None)
            process_inputs.pop(user, None)

        await call.message.answer("🔥 सभी Python processes kill कर दिए गए ✓")

    elif call.data == "help":
        await help_cmd(call.message)



# ----------------------------------------------------------
# HANDLE .py FILE + AUTO ERROR EXECUTION SYSTEM
# ----------------------------------------------------------
@dp.message(F.document)
async def handle_py(message: Message):
    if not message.document.file_name.endswith(".py"):
        return await message.answer("❗ सिर्फ .py फाइल भेजो!")

    os.makedirs("downloads", exist_ok=True)
    path = f"downloads/{message.document.file_name}"
    await bot.download(message.document, path)

    process = subprocess.Popen(
        ["python3", path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    uid = message.from_user.id
    running_processes[uid] = process
    process_inputs[uid] = process.stdin

    asyncio.create_task(auto_kill(process, uid))

    await message.answer("🟢 फ़ाइल रन हो रही है…\n⏳ Error आएगा तो मैं auto-run कर दूँगा")

    asyncio.create_task(watch_output(uid, message.chat.id))



# ----------------------------------------------------------
# AUTO WATCH OUTPUT + AUTO ERROR FEED TO TERMINAL
# ----------------------------------------------------------
async def watch_output(uid, chat_id):
    process = running_processes.get(uid)
    if not process:
        return

    while True:
        await asyncio.sleep(0.5)

        if process.poll() is not None:
            break

        try:
            out = process.stdout.readline()
            err = process.stderr.readline()
        except:
            out = err = ""

        text = (out + err).strip()
        if not text:
            continue

        await bot.send_message(chat_id, f"🖥 Output:\n{text}")

        # ERROR DETECTED → FEED INTO PYTHON TERMINAL
        if "error" in text.lower() or "exception" in text.lower():
            try:
                process_inputs[uid].write(text + "\n")
                process_inputs[uid].flush()
                await bot.send_message(chat_id, "⚠️ Error मिला — Auto-run कर दिया ✓")
            except:
                pass



# ----------------------------------------------------------
# /kill
# ----------------------------------------------------------
@dp.message(Command("kill"))
async def kill_me(message: Message):
    uid = message.from_user.id
    if uid not in running_processes:
        return await message.answer("❌ कोई Python नहीं चल रहा!")

    try: running_processes[uid].kill()
    except: pass

    running_processes.pop(uid, None)
    process_inputs.pop(uid, None)

    await message.answer("🛑 आपका Python kill कर दिया गया ✓")



# ----------------------------------------------------------
# /help
# ----------------------------------------------------------
@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("""
📌 *Bot Help*

▶️ .py file → Auto Run  
⚠️ Error आए तो auto-run हो जाएगा  
🛑 /kill → अपना Python बंद  
🔥 Kill All → Owner only
""")


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
