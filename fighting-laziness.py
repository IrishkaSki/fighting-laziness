import logging
import random
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('eco_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Хранилище данных
users_data = {}

# Конфигурация босса
BOSS_NAMES = ["Мега-Слизень 🐌", "Диванный Дракон 🐉", "Лорд Прокрастинации 👑", "Король Мусора 🗑️"]
BOSS_MAX_HP = 10000
BOSS_ATTACK_MIN = 50
BOSS_ATTACK_MAX = 200

# Эко-привычки (удары по боссу)
ECO_ACTIONS = {
    "sort_trash": {
        "name": "♻️ Рассортировать мусор",
        "damage": 500,
        "description": "Разделил мусор на перерабатываемый и обычный"
    },
    "reusable_bag": {
        "name": "🛍️ Использовать многоразовую сумку",
        "damage": 300,
        "description": "Не взял пластиковый пакет в магазине"
    },
    "save_water": {
        "name": "💧 Экономить воду",
        "damage": 200,
        "description": "Выключил кран пока чистил зубы"
    },
    "save_energy": {
        "name": "💡 Выключить свет",
        "damage": 200,
        "description": "Выключил свет в пустой комнате"
    },
    "thermos": {
        "name": "🍵 Использовать термос",
        "damage": 400,
        "description": "Налил напиток в свою кружку вместо стаканчика"
    },
    "walk": {
        "name": "🚶‍♂️ Пройтись пешком",
        "damage": 350,
        "description": "Прошел пешком вместо транспорта"
    },
    "compost": {
        "name": "🌱 Компостировать отходы",
        "damage": 450,
        "description": "Отправил органические отходы в компост"
    }
}

# Вредные привычки (атаки босса)
BAD_HABITS = {
    "plastic_bottle": {
        "name": "🥤 Купил напиток в пластике",
        "damage": 150,
        "description": "Босс атакует! Взял одноразовую бутылку"
    },
    "long_shower": {
        "name": "🚿 Долгий душ",
        "damage": 120,
        "description": "Босс атакует! Простоял в душе больше 10 минут"
    },
    "food_waste": {
        "name": "🗑️ Выбросил еду",
        "damage": 200,
        "description": "Босс атакует! Испортилась и была выброшена еда"
    },
    "doomscrolling": {
        "name": "📱 Залипал в телефоне 3+ часа",
        "damage": 180,
        "description": "Босс атакует! Потерял время на бесполезный скроллинг"
    }
}

# Класс игрока
class Player:
    def __init__(self, user_id: int, username: str):
        self.user_id = user_id
        self.username = username
        self.boss_hp = BOSS_MAX_HP
        self.player_hp = 1000
        self.boss_name = random.choice(BOSS_NAMES)
        self.score = 0
        self.actions_today = []
        self.start_date = datetime.now()
        self.week_end = self.start_date + timedelta(days=7)
        self.eco_points = 0
        self.last_bonus_date = None
        self.streak_days = 0
        logger.info(f"Создан новый игрок: {username} (ID: {user_id}), босс: {self.boss_name}")
        
    def attack_boss(self, damage: int, action_name: str) -> str:
        self.boss_hp -= damage
        self.score += damage
        self.eco_points += 1
        
        logger.info(f"Игрок {self.username} атаковал: {action_name}, урон: {damage}, HP босса: {self.boss_hp}")
        
        if self.boss_hp <= 0:
            self.boss_hp = 0
            logger.info(f"Игрок {self.username} ПОБЕДИЛ босса {self.boss_name}!")
            return self.generate_victory_anthem()
        
        # Босс контратакует с вероятностью 30%
        if random.random() < 0.3:
            boss_damage = random.randint(BOSS_ATTACK_MIN, BOSS_ATTACK_MAX)
            self.player_hp -= boss_damage
            logger.info(f"Босс {self.boss_name} контратакует игрока {self.username}, урон: {boss_damage}")
            return f"""⚔️ Ты нанес {damage} урона боссу!
💚 Здоровье босса: {self.boss_hp}/{BOSS_MAX_HP}
🗡️ {self.boss_name} контратакует! -{boss_damage} HP
❤️ Твое здоровье: {self.player_hp}/1000"""
        
        return f"""⚔️ Ты нанес {damage} урона боссу!
💚 Здоровье босса: {self.boss_hp}/{BOSS_MAX_HP}"""
    
    def take_damage(self, damage: int, habit_name: str) -> str:
        self.player_hp -= damage
        logger.warning(f"Игрок {self.username} получил урон {damage} от привычки: {habit_name}")
        
        if self.player_hp <= 0:
            self.player_hp = 0
            logger.info(f"Игрок {self.username} проиграл боссу {self.boss_name}")
            return f"""💀 {self.boss_name} нанес тебе {damage} урона!
Ты проиграл... Но не сдавайся! Начни новую неделю с /newgame"""
        
        return f"""👊 {self.boss_name} атакует! -{damage} HP
Причина: {habit_name}
❤️ Твое здоровье: {self.player_hp}/1000"""
    
    def generate_victory_anthem(self) -> str:
        anthems = [
            f"""🎉 ПОБЕДА! 🎉

Герой {self.username} поверг {self.boss_name}!
Планета Земля благодарит тебя за твои эко-подвиги!

🎵 Гимн победителя:
Ты мусор рассортировал, планету ты спасал,
С природой в гармонии наш герой шагал!
От пластика свободен твой путь теперь навек,
Ты настоящий эко-человек! 🌍

Статистика недели:
⭐ Очков эко-героя: {self.score}
🌱 Эко-действий: {self.eco_points}""",
            
            f"""🏆 ЭПИЧЕСКАЯ ПОБЕДА! 🏆

Пал {self.boss_name} от руки могучего {self.username}!

🎶 Триумфальная ода:
В битве с ленью и отходами
Ты показал нам всем пример!
Земля теперь свободно дышит,
Спасибо за твой эко-крафт!

📊 Итоги недели:
💪 Урона нанесено: {self.score}
🌿 Спасено деревьев: примерно {self.eco_points * 0.1:.1f}"""
        ]
        return random.choice(anthems)
    
    def get_stats(self) -> str:
        days_left = (self.week_end - datetime.now()).days
        return f"""📊 Статистика героя {self.username}:

👾 Босс: {self.boss_name}
💚 HP босса: {self.boss_hp}/{BOSS_MAX_HP}
❤️ Твое HP: {self.player_hp}/1000
⭐ Очки: {self.score}
🌱 Эко-действий: {self.eco_points}
🔥 Серия дней: {self.streak_days}
⏰ Дней до конца недели: {days_left}"""
    
    def get_daily_bonus(self) -> str:
        today = datetime.now().date()
        
        if self.last_bonus_date == today:
            return "🎁 Ты уже получил бонус сегодня! Возвращайся завтра."
        
        if self.last_bonus_date and (today - self.last_bonus_date).days == 1:
            self.streak_days += 1
        else:
            self.streak_days = 1
        
        self.last_bonus_date = today
        bonus_damage = 100 * self.streak_days
        
        # Применяем бонус
        self.boss_hp -= bonus_damage
        
        if self.boss_hp <= 0:
            self.boss_hp = 0
            return self.generate_victory_anthem()
        
        return f"""🎁 *Ежедневный бонус!*
Серия дней: {self.streak_days} 🔥
Бонусный урон: {bonus_damage}
💚 HP босса: {self.boss_hp}/{BOSS_MAX_HP}"""

# Команды бота
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    
    if user_id not in users_data:
        users_data[user_id] = Player(user_id, user.first_name)
    
    player = users_data[user_id]
    
    welcome_text = f"""🌍 *Добро пожаловать, {user.first_name}!*

Твоя миссия: победить *{player.boss_name}* за неделю!
У босса {BOSS_MAX_HP} HP, и он воплощает твою лень и вредные привычки.

🎮 *Как играть:*
✅ Выполняй эко-привычки — наноси урон боссу
❌ Вредные привычки — босс атакует тебя
🏆 Победи босса за 7 дней!

*Команды:*
/eco — отметить эко-действие
/oops — отметить вредную привычку
/stats — посмотреть статистику
/boss — посмотреть на босса
/daily — ежедневный бонус
/achievements — твои достижения
/newgame — начать новую игру"""
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def eco_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    keyboard = []
    for action_id, action_data in ECO_ACTIONS.items():
        keyboard.append([InlineKeyboardButton(
            f"{action_data['name']} (урон: {action_data['damage']})",
            callback_data=f"eco_{action_id}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🌟 *Выбери эко-действие:*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def bad_habit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    keyboard = []
    for habit_id, habit_data in BAD_HABITS.items():
        keyboard.append([InlineKeyboardButton(
            f"{habit_data['name']} (урон: {habit_data['damage']})",
            callback_data=f"bad_{habit_id}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "😱 *Признайся в вредной привычке:*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = users_data.get(user_id)
    
    if not player:
        await query.edit_message_text("Игра не найдена. Начни с /start")
        return
    
    if query.data.startswith("eco_"):
        action_id = query.data[4:]
        action = ECO_ACTIONS.get(action_id)
        
        if action:
            result = player.attack_boss(action['damage'], action['name'])
            
            response = f"""✅ *{action['name']}*
_{action['description']}_

{result}"""
            
            await query.edit_message_text(response, parse_mode='Markdown')
            
            if player.boss_hp <= 0:
                await context.bot.send_message(
                    chat_id=query.message.chat_id,
                    text="🎊 Поздравляем! Ты победил босса и сделал мир чище!"
                )
    
    elif query.data.startswith("bad_"):
        habit_id = query.data[4:]
        habit = BAD_HABITS.get(habit_id)
        
        if habit:
            result = player.take_damage(habit['damage'], habit['description'])
            
            response = f"""❌ *{habit['name']}*
_{habit['description']}_

{result}"""
            
            await query.edit_message_text(response, parse_mode='Markdown')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    player = users_data[user_id]
    await update.message.reply_text(player.get_stats())

async def show_boss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    player = users_data[user_id]
    
    hp_percentage = (player.boss_hp / BOSS_MAX_HP) * 100
    
    if hp_percentage > 75:
        boss_art = """🦠👾🦠
   👁️👁️   
    👄    
  💚💚💚  
 💚💚💚💚"""
        mood = "😈 Здоров и зол!"
    elif hp_percentage > 50:
        boss_art = """ 🦠👾🦠 
   👁️👁️  
    👄   
  💚💚💚 
 💚💚💚"""
        mood = "😤 Ранен, но опасен"
    elif hp_percentage > 25:
        boss_art = """  🦠👾  
   👁️👁️ 
    👄  
  💚💚"""
        mood = "😰 Теряет силы"
    else:
        boss_art = """   🦠   
   👁️   
   👄   
   💚"""
        mood = "💀 При смерти!"
    
    hp_bar_length = 20
    filled = int((player.boss_hp / BOSS_MAX_HP) * hp_bar_length)
    hp_bar = "█" * filled + "░" * (hp_bar_length - filled)
    
    boss_info = f"""👾 *{player.boss_name}*
{mood}

{boss_art}
HP: [{hp_bar}] {player.boss_hp}/{BOSS_MAX_HP}

Босс олицетворяет: лень, загрязнение планеты, пластиковые отходы

Наноси урон с помощью /eco"""
    
    await update.message.reply_text(boss_info, parse_mode='Markdown')

async def daily_bonus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    player = users_data[user_id]
    result = player.get_daily_bonus()
    await update.message.reply_text(result, parse_mode='Markdown')

async def achievements(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in users_data:
        await update.message.reply_text("Сначала начни игру командой /start")
        return
    
    player = users_data[user_id]
    
    achievements_list = []
    
    if player.eco_points >= 1:
        achievements_list.append("🌱 Начинающий эко-герой")
    if player.eco_points >= 5:
        achievements_list.append("♻️ Мастер переработки")
    if player.score >= 2000:
        achievements_list.append("⚔️ Охотник на боссов")
    if player.score >= 5000:
        achievements_list.append("🗡️ Легендарный воин")
    if player.player_hp >= 900:
        achievements_list.append("🛡️ Мастер защиты")
    if player.boss_hp <= 5000:
        achievements_list.append("🎯 Меткий стрелок")
    if player.boss_hp <= 0:
        achievements_list.append("👑 Победитель слизней")
    
    if not achievements_list:
        achievements_list.append("🎮 Начни играть, чтобы получить достижения!")
    
    achievements_text = "🏆 *Твои достижения:*\n\n" + "\n".join(f"• {ach}" for ach in achievements_list)
    await update.message.reply_text(achievements_text, parse_mode='Markdown')

async def new_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    
    users_data[user_id] = Player(user_id, user.first_name)
    
    await update.message.reply_text(
        f"""🔄 *Новая игра началась!*
Твой новый враг: {users_data[user_id].boss_name}
У тебя 7 дней на победу!
Начни с команды /eco чтобы атаковать!""",
        parse_mode='Markdown'
    )

def main():
    TOKEN = "YOUR_BOT_TOKEN_HERE"
    
    application = Application.builder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("eco", eco_action))
    application.add_handler(CommandHandler("oops", bad_habit))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("boss", show_boss))
    application.add_handler(CommandHandler("daily", daily_bonus))
    application.add_handler(CommandHandler("achievements", achievements))
    application.add_handler(CommandHandler("newgame", new_game))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    logger.info("Бот запущен!")
    print("Бот запущен!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()