import os
import asyncio
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# === Атомные массы ===
ATOMIC_MASS = {
    'H': 1.008, 'He': 4.003, 'Li': 6.94, 'Be': 9.012, 'B': 10.81,
    'C': 12.011, 'N': 14.007, 'O': 15.999, 'F': 18.998, 'Ne': 20.180,
    'Na': 22.990, 'Mg': 24.305, 'Al': 26.982, 'Si': 28.085, 'P': 30.974,
    'S': 32.06, 'Cl': 35.45, 'Ar': 39.948, 'K': 39.098, 'Ca': 40.078,
    'Sc': 44.956, 'Ti': 47.867, 'V': 50.942, 'Cr': 51.996, 'Mn': 54.938,
    'Fe': 55.845, 'Co': 58.933, 'Ni': 58.693, 'Cu': 63.546, 'Zn': 65.38,
    'Ga': 69.723, 'Ge': 72.630, 'As': 74.922, 'Se': 78.971, 'Br': 79.904,
    'Kr': 83.798, 'Rb': 85.468, 'Sr': 87.62, 'Y': 88.906, 'Zr': 91.224,
    'Nb': 92.906, 'Mo': 95.95, 'Tc': 98.0, 'Ru': 101.07, 'Rh': 102.91,
    'Pd': 106.42, 'Ag': 107.87, 'Cd': 112.41, 'In': 114.82, 'Sn': 118.71,
    'Sb': 121.76, 'Te': 127.60, 'I': 126.90, 'Xe': 131.29, 'Cs': 132.91,
    'Ba': 137.33, 'La': 138.91, 'Ce': 140.12, 'Pr': 140.91, 'Nd': 144.24,
    'Pm': 145.0, 'Sm': 150.36, 'Eu': 151.96, 'Gd': 157.25, 'Tb': 158.93,
    'Dy': 162.50, 'Ho': 164.93, 'Er': 167.26, 'Tm': 168.93, 'Yb': 173.05,
    'Lu': 174.97, 'Hf': 178.49, 'Ta': 180.95, 'W': 183.84, 'Re': 186.21,
    'Os': 190.23, 'Ir': 192.22, 'Pt': 195.08, 'Au': 196.97, 'Hg': 200.59,
    'Tl': 204.38, 'Pb': 207.2, 'Bi': 208.98, 'Po': 209.0, 'At': 210.0,
    'Rn': 222.0, 'Fr': 223.0, 'Ra': 226.0, 'Ac': 227.0, 'Th': 232.04,
    'Pa': 231.04, 'U': 238.03,
}

import re

def molar_mass(formula: str) -> float:
    formula = formula.replace('·', '.').replace('*', '.')
    parts = formula.split('.')
    total = 0.0
    for part in parts:
        m = re.match(r'^(\d+)(.+)$', part)
        coef = 1
        if m:
            coef = int(m.group(1))
            part = m.group(2)
        total += coef * _parse_part(part)
    return total

def _parse_part(s: str) -> float:
    while '(' in s:
        m = re.search(r'\(([^()]+)\)(\d*)', s)
        if not m:
            raise ValueError(f"Ошибка в скобках: {s}")
        inner = m.group(1)
        mult = int(m.group(2)) if m.group(2) else 1
        mass_inner = _parse_simple(inner)
        s = s[:m.start()] + f"{mass_inner * mult}" + s[m.end():]
    result = 0.0
    for token in re.findall(r'([\d.]+)', s):
        result += float(token)
    s = re.sub(r'[\d.]+', '', s)
    result += _parse_simple(s)
    return result

def _parse_simple(s: str) -> float:
    total = 0.0
    for el, num in re.findall(r'([A-Z][a-z]?)(\d*)', s):
        if el not in ATOMIC_MASS:
            raise ValueError(f"Неизвестный элемент: {el}")
        total += ATOMIC_MASS[el] * (int(num) if num else 1)
    return total

def init_db():
    conn = sqlite3.connect('/tmp/chem_journal.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS experiments
                 (id INTEGER PRIMARY KEY, date TEXT, formula TEXT,
                  mass REAL, target TEXT, result REAL)''')
    conn.commit()
    return conn

conn = init_db()

def calc_proportion(formula, mass_g, target, cf=1, ct=1):
    Mf = molar_mass(formula)
    Mt = molar_mass(target)
    nf = mass_g / Mf
    nt = nf * (ct / cf)
    mt = nt * Mt
    return Mf, Mt, nf, nt, mt

@dp.message(Command("start"))
async def start(msg: types.Message):
    await msg.answer(
        "🧪 Химический ассистент\n\n"
        "/mm H2SO4 — молярная масса\n"
        "/calc H2SO4 10 Na2SO4 1 1 — пропорция\n"
        "   (формула масса_г продукт коэф_исх коэф_прод)\n"
        "/journal — последние 10 опытов\n"
        "/help — помощь"
    )

@dp.message(Command("help"))
async def help_cmd(msg: types.Message):
    await msg.answer(
        "📖 Как пользоваться:\n\n"
        "1️⃣ /mm H2SO4\n"
        "2️⃣ /calc H2SO4 10 Na2SO4 1 1\n"
        "   H2SO4 — исходное, 10 — граммы,\n"
        "   Na2SO4 — продукт, 1 и 1 — коэффициенты\n"
        "3️⃣ /journal"
    )

@dp.message(Command("mm"))
async def mm_cmd(msg: types.Message):
    try:
        parts = msg.text.split(maxsplit=1)
        if len(parts) < 2:
            await msg.answer("Формат: /mm H2SO4")
            return
        formula = parts[1].strip()
        mm = molar_mass(formula)
        await msg.answer(f"📐 M({formula}) = {mm:.2f} г/моль")
    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")

@dp.message(Command("calc"))
async def calc_cmd(msg: types.Message):
    try:
        parts = msg.text.split()
        if len(parts) != 6:
            await msg.answer("Формат: /calc H2SO4 10 Na2SO4 1 1")
            return
        formula = parts[1]
        mass = float(parts[2])
        target = parts[3]
        cf = int(parts[4])
        ct = int(parts[5])

        Mf, Mt, nf, nt, mt = calc_proportion(formula, mass, target, cf, ct)

        text = (
            f"📐 Расчёт по пропорции\n"
            f"━━━━━━━━━━━━━━━\n"
            f"M({formula}) = {Mf:.2f} г/моль\n"
            f"n({formula}) = {mass} / {Mf:.2f} = {nf:.4f} моль\n\n"
            f"По уравнению: {cf} моль {formula} → {ct} моль {target}\n"
            f"n({target}) = {nt:.4f} моль\n"
            f"M({target}) = {Mt:.2f} г/моль\n\n"
            f"✅ m({target}) = {mt:.2f} г"
        )
        await msg.answer(text)

        c = conn.cursor()
        c.execute("INSERT INTO experiments (date, formula, mass, target, result) VALUES (?,?,?,?,?)",
                  (datetime.now().strftime("%Y-%m-%d %H:%M"), formula, mass, target, mt))
        conn.commit()
    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")

@dp.message(Command("journal"))
async def journal_cmd(msg: types.Message):
    c = conn.cursor()
    rows = list(c.execute("SELECT date, formula, mass, target, result FROM experiments ORDER BY id DESC LIMIT 10"))
    if not rows:
        await msg.answer("📓 Журнал пуст. Сделайте расчёт через /calc")
        return
    text = "📓 Последние опыты:\n━━━━━━━━━━━━━━━\n"
    for r in rows:
        text += f"📅 {r[0]}\n   {r[1]} ({r[2]} г) → {r[3]}: {r[4]:.2f} г\n\n"
    await msg.answer(text)

@dp.message()
async def echo(msg: types.Message):
    await msg.answer("Не понял. Напиши /help")

from aiohttp import web

async def handle(request):
    return web.Response(text="Бот успешно работает 24/7!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    print("Веб-сервер запущен на порту 8080")

async def main():
    print("Бот запущен...")
    await start_web_server()
    await dp.start_polling(bot)

if name == "main":
    asyncio.run(main())
