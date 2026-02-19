#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import logging
from datetime import datetime, time
import pytz
from telegram import Bot
from telegram.error import TelegramError
from posts_data import POSTS

# Настройки
BOT_TOKEN = "8528966418:AAEaNTiViBmHmPpQK7U-1a6RMClwQ5U459s"
CHANNEL_ID = "@prost0wb"  # Или используйте числовой ID канала
TIMEZONE = pytz.timezone('Europe/Moscow')  # UTC+3

# Расписание публикаций (по московскому времени)
SCHEDULE = [
    time(10, 30),  # Первый пост в 10:30
    time(17, 0),   # Второй пост в 17:00
]

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Индекс текущего поста (сохраняется между запусками)
current_post_index = 0


async def send_post(bot: Bot, post_data: dict):
    """Отправить пост в канал"""
    try:
        if post_data.get("image"):
            # Отправляем пост с картинкой
            await bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=post_data["image"],
                caption=post_data["text"],
                parse_mode=None
            )
        else:
            # Отправляем только текст
            await bot.send_message(
                chat_id=CHANNEL_ID,
                text=post_data["text"],
                parse_mode=None
            )
        logger.info(f"Пост #{current_post_index + 1} успешно опубликован")
        return True
    except TelegramError as e:
        logger.error(f"Ошибка при публикации поста: {e}")
        return False


async def publish_next_post():
    """Опубликовать следующий пост по расписанию"""
    global current_post_index
    
    bot = Bot(token=BOT_TOKEN)
    
    # Получаем следующий пост (циклично)
    post = POSTS[current_post_index % len(POSTS)]
    
    # Публикуем
    success = await send_post(bot, post)
    
    if success:
        # Переходим к следующему посту
        current_post_index += 1
        # Сохраняем индекс в файл для персистентности
        with open('/home/ubuntu/bot_state.txt', 'w') as f:
            f.write(str(current_post_index))


def load_state():
    """Загрузить состояние бота (индекс текущего поста)"""
    global current_post_index
    try:
        with open('/home/ubuntu/bot_state.txt', 'r') as f:
            current_post_index = int(f.read().strip())
            logger.info(f"Загружено состояние: текущий пост #{current_post_index + 1}")
    except FileNotFoundError:
        logger.info("Файл состояния не найден, начинаем с первого поста")
        current_post_index = 0


async def scheduler():
    """Основной планировщик публикаций"""
    logger.info("Бот запущен и ожидает времени публикации...")
    logger.info(f"Расписание: {[t.strftime('%H:%M') for t in SCHEDULE]}")
    logger.info(f"Часовой пояс: {TIMEZONE}")
    logger.info(f"Всего постов в базе: {len(POSTS)}")
    
    while True:
        now = datetime.now(TIMEZONE)
        current_time = now.time()
        
        # Проверяем, пора ли публиковать
        for scheduled_time in SCHEDULE:
            # Проверяем, что текущее время совпадает с запланированным (с точностью до минуты)
            if (current_time.hour == scheduled_time.hour and 
                current_time.minute == scheduled_time.minute):
                
                logger.info(f"Время публикации! {now.strftime('%Y-%m-%d %H:%M:%S')}")
                await publish_next_post()
                
                # Ждём 60 секунд, чтобы не публиковать дважды в одну минуту
                await asyncio.sleep(60)
        
        # Проверяем каждые 30 секунд
        await asyncio.sleep(30)


async def test_post():
    """Тестовая функция для немедленной публикации поста"""
    global current_post_index
    load_state()
    
    logger.info("ТЕСТОВЫЙ РЕЖИМ: Публикуем следующий пост прямо сейчас...")
    await publish_next_post()
    logger.info(f"Следующий пост будет #{current_post_index + 1}")


def main():
    """Главная функция"""
    # Загружаем состояние
    load_state()
    
    # Запускаем планировщик
    asyncio.run(scheduler())


if __name__ == "__main__":
    # Для тестирования раскомментируйте следующую строку:
    # asyncio.run(test_post())
    
    # Для запуска в продакшене используйте:
    main()
