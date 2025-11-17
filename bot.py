import asyncio
import os
import subprocess
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

# -----------------------------
#  YOUR BOT TOKEN + OWNER ID
# -----------------------------
TOKEN = "8209871017:AAFeSfWiNt9GxP-UxFhRPF7oLK1dKXXIp_k"
OWNER_ID = 6437994839  # अपना Telegram user ID डाल देना

bot = Bot(token=TOKEN)
dp = Dispatcher()

COMMAND_FILE = "commands.txt"

running_processes = {}
process_inputs = {}

# ----------------------------------------------------------
# AUTO INSTALL MISSING LIBRARIES
# ----------------------------------------------------------
async def auto_install_missing_lib(error_text: str) -> str:
    lines = error_text.lower().split("\n")
    missing = []

    for line in lines:
        if "no module named" in line:
            try:
                lib = line.split("named")[-1].replace("'", "").strip()
                if lib:
                    missing.append(lib)
            except:
                pass

    output = ""
    for lib in missing:
        result = subprocess.run(
            f"pip install {lib}",
            shell=True,
            capture_output=True,
            text=True
        )
        output += f"\n📦 Installing {lib}:\n" + result.stdout + result.stderr

    if not missing:
        return "No missing libraries found."

    return output


# ----------------------------------------------------------
# LOAD COMMANDS
# ----------------------------------------------------------
def load_commands():
    if not os.path.exists(COMMAND_FILE):
        return []
    with open(COMMAND_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


# ----------------------------------------------------------
# MAIN MENU BUTTONS
# ----------------------------------------------------------
def main_menu():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Run Python File", callback_data="run_py")],
        [InlineKeyboardButton(text="💻 Send Python Command (/r)", callback_data="send_r")],
        [InlineKeyboardButton(text="🛑 Kill My Python", callback_data="kill_my")],
        [InlineKeyboardButton(text="🔥 Kill All (Owner)", callback_data="kill_all")],
        [InlineKeyboardButton(text="📜 Commands List", callback_data="cmds")],
        [InlineKeyboardButton(text="🆘 Help Menu", callback_data="help")]
    ])
    return kb


# ----------------------------------------------------------
# AUTO KILL AFTER 5 MINUTES
# ----------------------------------------------------------
async def auto_kill(process: subprocess.Popen, user_id: int):
    await asyncio.sleep(300)
    try:
        process.kill()
    except:
        pass

    if user_id in running_processes:
        del running_processes[user_id]
    if user_id in process_inputs:
        del process_inputs[user_id]

    await bot.send_message(user_id, "⏳ 5 मिनट पूरे — आपका Python बंद कर दिया गया ✓")


# ----------------------------------------------------------
# /start
# ----------------------------------------------------------
@dp.message(Command("start"))
async def start_cmd(message: Message):
    await message.answer(
        "👋 Welcome! नीचे Menu से कोई भी ऑप्शन चुनें:",
        reply_markup=main_menu()
    )


# ----------------------------------------------------------
# BUTTON HANDLERS
# ----------------------------------------------------------
@dp.callback_query()
async def callback_handler(call):
    uid = call.from_user.id

    if call.data == "run_py":
        await call.message.answer("📁 कोई भी .py फ़ाइल भेजो — मैं चला दूँगा!")

    elif call.data == "send_r":
        await call.message.answer("💻 /r <command>\nजैसे: /r print('hello')")

    elif call.data == "kill_my":
        if uid not in running_processes:
            await call.message.answer("❌ कोई Python process नहीं चल रहा!")
        else:
            try:
                running_processes[uid].kill()
            except:
                pass

            del running_processes[uid]
            if uid in process_inputs:
                del process_inputs[uid]

            await call.message.answer("🛑 आपका Python process kill कर दिया गया ✓")

    elif call.data == "kill_all":
        if uid != OWNER_ID:
            await call.message.answer("❌ यह सिर्फ OWNER चला सकता है!")
            return

        if not running_processes:
            await call.message.answer("🔹 अभी कोई Python process नहीं चल रहा!")
            return

        killed = 0
        for user, process in list(running_processes.items()):
            try:
                process.kill()
                killed += 1
            except:
                pass
            del running_processes[user]
            if user in process_inputs:
                del process_inputs[user]

        await call.message.answer(f"🔥 सभी {killed} Python processes kill कर दिए गए ✓")

    elif call.data == "cmds":
        cmds = load_commands()
        if not cmds:
            await call.message.answer("⚠ commands.txt खाली है!")
        else:
            await call.message.answer("📜 Commands:\n" + "\n".join(cmds))

    elif call.data == "help":
        await help_cmd(call.message)


# ----------------------------------------------------------
# HANDLE .py FILE
# ----------------------------------------------------------
@dp.message(F.document)
async def handle_py(message: Message):
    if not message.document.file_name.endswith(".py"):
        await message.answer("❗ सिर्फ .py फाइल भेजो!")
        return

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

    await message.answer(
        f"🟢 `{message.document.file_name}` चल रहा है!\n"
        "💻 /r <cmd> भेजकर Python में command डालो\n"
        "⏳ Auto Kill = 5 मिनट"
    )


# ----------------------------------------------------------
# /r COMMAND (SEND TO PYTHON TERMINAL)
# ----------------------------------------------------------
@dp.message(F.text.startswith("/r "))
async def run_cmd(message: Message):
    uid = message.from_user.id

    if uid not in running_processes:
        await message.answer("❌ आपका Python process चल नहीं रहा!")
        return

    cmd = message.text.replace("/r ", "")

    try:
        process_inputs[uid].write(cmd + "\n")
        process_inputs[uid].flush()

        await asyncio.sleep(1)

        try:
            out, err = running_processes[uid].communicate(timeout=1)
        except:
            out, err = "", ""

        reply = (out or "") + (err or "")
        if not reply.strip():
            reply = "✔ Command भेज दिया गया."

        await message.answer(f"🖥 Output:\n{reply}")

    except Exception as e:
        await message.answer(f"❌ Error:\n{e}")


# ----------------------------------------------------------
# /kill
# ----------------------------------------------------------
@dp.message(Command("kill"))
async def kill_me(message: Message):
    uid = message.from_user.id
    if uid not in running_processes:
        await message.answer("❌ कोई Python नहीं चल रहा!")
        return

    try:
        running_processes[uid].kill()
    except:
        pass

    del running_processes[uid]
    if uid in process_inputs:
        del process_inputs[uid]

    await message.answer("🛑 आपका Python kill कर दिया गया ✓")


# ----------------------------------------------------------
# /help
# ----------------------------------------------------------
@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("""
📌 *Bot Help*

▶️ .py file → Auto Run  
💻 /r <cmd> → Python input  
🛑 /kill → अपना Python बंद  
🔥 /killall → सब बंद (Owner)

📜 /cmds → commands.txt list  
🔄 /reload → reload commands  
""")


# ----------------------------------------------------------
# START BOT
# ----------------------------------------------------------
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
