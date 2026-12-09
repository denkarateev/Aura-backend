#!/usr/bin/env python3
"""
Seed all bundled lounges from BrandCatalog.swift into lounge_catalog table.
Skips myata_platinum (already has real photos+description).
Downloads heroImageURL images to /app/static/lounges/{brand_id}/cover.jpg
Serves at http://188.253.19.166:8000/static/lounges/{brand_id}/cover.jpg
"""

import os
import json
import urllib.request
import urllib.error
import psycopg2

BASE_URL = "http://188.253.19.166:8000"
STATIC_DIR = "/app/static/lounges"
SKIP_IDS = {"myata_platinum"}

# ---------------------------------------------------------------------------
# Lounge data extracted faithfully from BrandCatalog.swift
# ---------------------------------------------------------------------------
LOUNGES = [
    {
        "brand_id": "garden_lounge_korolev",
        "title": "Garden Lounge",
        "category": "lounge",
        "accent_hex": "9BD96A",
        "secondary_hex": "1B2A14",
        "badge": "Lounge spot",
        "tagline": "Сеть лаунж-баров с европейской кухней, кальянами и арт-декором в Королёве и Мытищах.",
        "summary": "Garden Lounge — сеть лаунж-пространств для комфортного отдыха. Сочетают европейскую кухню и уникальный дизайн с арт-декором и живыми растениями. 3 локации: Королёв (Циолковского + Подмосковная) и Мытищи (Стрелковый переулок).",
        "signature": "Сильная сторона сети: интерьер с неоновой вывеской, античными статуями, живыми растениями и подсвеченной «облачной» инсталляцией над барной стойкой.",
        "heritage": "В app Garden Lounge подходит для подборок «уют», «компании», «PlayStation-вечера» и тематических партнёрских коллабораций с табачными брендами.",
        "best_for": "Долгие посадки в компании, тематические турниры, PlayStation-вечера, дни рождения (−15% ±7 дней), отдых с кухней.",
        "lines": [
            "Циолковского 6А · Королёв",
            "Подмосковная 7 · Королёв",
            "Стрелковый пер. 3 · Мытищи",
            "Европейская кухня",
            "PlayStation + настольные игры",
            "Парковка",
            "−25% будни до 18:00 (happy hours)"
        ],
        "highlights": ["3 локации", "Кухня", "PlayStation", "Парковка"],
        "aliases": ["garden lounge", "garden", "гарден лаунж", "гарден", "garden_lounge_korolev", "garden lounge korolev", "garden lounge mytischi"],
        "hero_symbol": "leaf.fill",
        "logo_image_url": None,
        "hero_image_url_src": "http://188.253.19.166:8000/static/lounges/garden_lounge_korolev_cover.jpg",
        "official_authors": ["Garden Lounge", "Garden Lounge Korolev", "Garden Lounge Mytischi", "garden_lounge_korolev", "promoloungeru", "Гарден лаунж", "Гарден", "Гарден Лаунж"],
        "venue_address": "Королёв, пр. Циолковского, 6А",
        "nearest_metro": None,
        "venue_latitude": 55.9134,
        "venue_longitude": 37.8259,
        "venue_hours": "Вс-Чт 14:00-03:00 · Пт-Сб 14:00-05:00",
        "venue_price": None,
        "venue_format": "lounge · кухня · PlayStation · 3 локации",
        "venue_phone": "+7 (910) 000-11-35",
        "venue_booking_url": None,
        "venue_menu_url": None,
        "venue_loyalty_title": "Garden Guest",
        "venue_loyalty_summary": "Happy hours -25% будни до 18:00, -10% за отзыв, -15% в день рождения (±7 дней).",
        "articles": [],
        "menu_highlights": [],
        "service_cards": [],
    },
    {
        "brand_id": "secret_yauza",
        "title": "Secret Lounge Yauza",
        "category": "lounge",
        "accent_hex": "4FE0D2",
        "secondary_hex": "112A2E",
        "badge": "Lounge spot",
        "tagline": "Камерный lounge на Яузской, 5 с приватными комнатами и длинной вечерней посадкой.",
        "summary": "По Menzy и where2smoke Secret Lounge Yauza работает как городской lounge-спот с двумя VIP-комнатами, парковкой по звонку и кальянами от 1300₽. Для app это хороший профиль места, вокруг которого можно строить подборки миксов, брендовые сторис и будущие партнёрские кампании.",
        "signature": "Сильная сторона места: не клубный шум, а приватный lounge-формат под компанию, длинную сессию и вечерние брендовые активности.",
        "heritage": "В приложении Secret Lounge Yauza читается как точка, где можно не только курить, но и делать коллаборации с брендами, подборки «где попробовать» и специальные lounge-рецепты.",
        "best_for": "Подходит для lounge-подборок, сторисов заведений, коллабораций с табачными брендами, вкуса месяца и будущего раздела «где покурить».",
        "lines": ["Основной зал", "2 VIP-комнаты", "Приватный lounge-формат", "Парковка по звонку", "Instagram @gallery_secret_lounge", "Telegram @gsllounge"],
        "highlights": ["VIP", "Приватно", "Парковка"],
        "aliases": ["secret lounge", "gallery secret lounge", "secret yauza", "secret lounge yauza", "галерея secret lounge"],
        "hero_symbol": "sofa.fill",
        "logo_image_url": None,
        "hero_image_url_src": "http://188.253.19.166:8000/static/lounges/secret_yauza_cover.jpg",
        "official_authors": ["Secret Lounge Yauza", "Gallery Secret Lounge", "Secret Lounge", "gallery_secret_lounge", "secretloungeyauza"],
        "venue_address": "Яузская ул., 5, БЦ «Яузская 5»",
        "nearest_metro": "Курская",
        "venue_latitude": 55.7510,
        "venue_longitude": 37.6437,
        "venue_hours": "Пн-Чт, Вс 14:00-03:00 · Пт-Сб до 04:00",
        "venue_price": "от 1300₽",
        "venue_format": "2 VIP · приватный lounge · парковка",
        "venue_phone": None,
        "venue_booking_url": "https://menzy.ru/secretyauza?ysclid=mn767mnk9x929861929",
        "venue_menu_url": None,
        "venue_loyalty_title": "Secret Guest",
        "venue_loyalty_summary": "Чем чаще заходишь в lounge, тем выше персональная скидка и приоритет на вечерние посадки.",
        "articles": [
            {"id": "secret_news_vip", "title": "VIP-комнаты и приватный формат", "subtitle": "Две отдельные комнаты под компанию и более закрытую вечернюю посадку.", "tag": "Формат", "image_url": "https://where2smoke.net/img/Moscow/gallerysecret/1391015_6.jpg"},
            {"id": "secret_news_service", "title": "Парковка и сервис по звонку", "subtitle": "Заведение делает ставку на спокойный сервис, приватность и длинную lounge-сессию.", "tag": "Сервис", "image_url": "https://where2smoke.net/img/Moscow/gallerysecret/1391034_0.jpg"}
        ],
        "menu_highlights": [
            {"id": "secret_signature", "title": "Signature lounge", "subtitle": "Спокойная приватная посадка под долгую сессию.", "icon_name": "sofa.fill"},
            {"id": "secret_vip", "title": "VIP-комнаты", "subtitle": "Отдельные комнаты под компанию и поздний вечер.", "icon_name": "person.3.fill"},
            {"id": "secret_late", "title": "Вечерний формат", "subtitle": "Поздняя посадка, приватный сервис и длинный lounge-сценарий.", "icon_name": "moon.stars.fill"}
        ],
        "service_cards": [
            {"id": "secret_booking", "title": "Открыть карточку lounge", "subtitle": "Контакты, адрес и быстрый вход в место.", "icon_name": "calendar.badge.plus", "destination_url": "https://menzy.ru/secretyauza?ysclid=mn767mnk9x929861929"}
        ],
    },
    {
        "brand_id": "hookahplace_mars",
        "title": "HookahPlace MARS",
        "category": "lounge",
        "accent_hex": "FF6A43",
        "secondary_hex": "2A1110",
        "badge": "Gastro lounge",
        "tagline": "Круглосуточный гастро-lounge на Маросейке с VIP-зоной, авторской кухней и сильным ночным вайбом.",
        "summary": "По официальной странице HookahPlace MARS это круглосуточное гастро-пространство в центре Москвы, где кальянный отдых собран вместе с кухней, баром, DJ-сетами и приватной VIP-зоной. Для app это сильный lounge-профиль с ясным сценарием броней, меню и loyalty-слоя.",
        "signature": "Сильная сторона места: не просто кальянная, а полноценный gastro-lounge с кухней, баром и ночной программой.",
        "heritage": "В приложении HookahPlace MARS хорошо читается как партнёрская lounge-точка для вечерних подборок, броней столов, спецпредложений и брендовых событий.",
        "best_for": "Подходит для lounge-историй, гастро-подборок, вечерних сетов, VIP-брони и партнёрских активностей с табачными брендами.",
        "lines": ["Круглосуточно", "VIP-зона", "Авторские коктейли", "Кухня", "Бар", "Бронь столов", "События", "Dog-friendly"],
        "highlights": ["24/7", "Кухня", "VIP"],
        "aliases": ["hookahplace mars", "hookah place mars", "маросейка", "hookahplace maroseyka", "hookahplace маросейка", "hp mars"],
        "hero_symbol": "sparkles.rectangle.stack.fill",
        "logo_image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/01/hp_mars_logo.png",
        "hero_image_url_src": "https://api.russianhookah.ru/wp-content/uploads/2024/01/img_0264-hdr.jpg",
        "official_authors": ["HookahPlace MARS", "HP MARS", "Hookah Place MARS", "HookahPlaceMars"],
        "venue_address": "Москва, ул. Маросейка, 7/8 c.1",
        "nearest_metro": "Китай-город",
        "venue_latitude": 55.7572,
        "venue_longitude": 37.6365,
        "venue_hours": "Круглосуточно",
        "venue_price": "по брони",
        "venue_format": "VIP · кухня · бар · спорт",
        "venue_phone": "+7 977 321-21-21",
        "venue_booking_url": "https://hookahplace.ru/places/hookahplace-marosejka/?ysclid=mn7e94cccl52047423",
        "venue_menu_url": "https://hp-mars.ru",
        "venue_loyalty_title": "MARS Guest Pass",
        "venue_loyalty_summary": "Локальная loyalty-карта lounge: чем больше визитов, тем выше скидка на стол, приоритет на VIP и доступ к спецпредложениям.",
        "articles": [
            {"id": "mars_news_247", "title": "Круглосуточный lounge-ритм", "subtitle": "HookahPlace MARS держит формат 24/7 и собирает вокруг этого ночной сценарий заведения.", "tag": "Новости", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/01/img_0264-hdr.jpg"},
            {"id": "mars_news_kitchen", "title": "Кухня, бар и сезонные позиции", "subtitle": "Вместо чисто кальянного формата место подаётся как полноценный gastro-lounge с меню и баром.", "tag": "Меню", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/01/img_0264-hdr.jpg"},
            {"id": "mars_news_loyalty", "title": "VIP и бонусы для постоянных гостей", "subtitle": "Отдельная зона, вечерний формат и loyalty-подача хорошо ложатся в раздел спецпредложений заведения.", "tag": "Акции", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/01/hp_mars_logo.png"}
        ],
        "menu_highlights": [
            {"id": "mars_europe", "title": "Европейская кухня", "subtitle": "База меню с гастро-подачей и авторскими акцентами.", "icon_name": "fork.knife"},
            {"id": "mars_panasia", "title": "Паназиатские техники", "subtitle": "Сильный вкусовой акцент для позднего ужина и компании.", "icon_name": "takeoutbag.and.cup.and.straw.fill"},
            {"id": "mars_cocktails", "title": "Авторские коктейли", "subtitle": "Алкогольные и безалкогольные позиции под вечерний ритм.", "icon_name": "wineglass.fill"},
            {"id": "mars_season", "title": "Сезонные предложения", "subtitle": "Спецпредложения от шефа и событийные подачи.", "icon_name": "sparkles"}
        ],
        "service_cards": [
            {"id": "mars_book", "title": "Забронировать стол", "subtitle": "Прямой вход в официальную страницу брони.", "icon_name": "calendar.badge.plus", "destination_url": "https://hookahplace.ru/places/hookahplace-marosejka/?ysclid=mn7e94cccl52047423"},
            {"id": "mars_menu", "title": "Меню и бар", "subtitle": "Открыть сайт заведения и посмотреть формат кухни.", "icon_name": "menucard.fill", "destination_url": "https://hp-mars.ru"},
            {"id": "mars_call", "title": "Позвонить", "subtitle": "+7 977 321-21-21", "icon_name": "phone.fill", "destination_url": "tel://79773212121"},
            {"id": "mars_vip_service", "title": "VIP и вечеринки", "subtitle": "Ночная программа, DJ и приватная зона.", "icon_name": "party.popper.fill", "destination_url": "https://hookahplace.ru/places/hookahplace-marosejka/?ysclid=mn7e94cccl52047423"}
        ],
    },
    {
        "brand_id": "hookahplace_vdnh",
        "title": "HookahPlace VDNH",
        "category": "lounge",
        "accent_hex": "C7FF5D",
        "secondary_hex": "231B14",
        "badge": "View lounge",
        "tagline": "Большой lounge у колеса обозрения «Солнце Москвы» с верандой, VIP-комнатами, двумя барами и караоке.",
        "summary": "По официальному сайту HookahPlace VDNH это крупное заведение у ВДНХ с панорамным видом, летней верандой, двумя этажами, тремя VIP-комнатами, авторской кухней и собственным loyalty welcome-бонусом. Для app это сильный lounge-профиль с ясными блоками меню, сервиса и акций.",
        "signature": "Сильная сторона места: не камерный формат, а большой lounge под компанию, вид, вечерние брони и событийную посадку.",
        "heritage": "В приложении HookahPlace VDNH логично подавать как partner-lounge с welcome-оффером, видом на ВДНХ, большим меню и понятными правилами по зонам и депозитам.",
        "best_for": "Подходит для lounge-story, акций, welcome-card, террасы, VIP-брони и сценариев «куда пойти вечером».",
        "lines": ["Вид на ВДНХ", "Колесо «Солнце Москвы»", "2 этажа", "Большая веранда", "3 VIP-комнаты", "2 бара", "Караоке", "Авторская кухня"],
        "highlights": ["Веранда", "VIP", "Караоке"],
        "aliases": ["hookahplace vdnh", "hookah place vdnh", "hp vdnh", "вднх", "hookahplace вднх"],
        "hero_symbol": "sun.max.fill",
        "logo_image_url": "https://static.tildacdn.com/tild3363-3030-4533-b631-623237633962/Layer_8_.png",
        "hero_image_url_src": "https://static.tildacdn.com/tild6239-6439-4265-b663-373031366132/DSC08521_1.jpg",
        "official_authors": ["HookahPlace VDNH", "Hookah Place VDNH", "HP VDNH", "hookahplace_vdnh"],
        "venue_address": "Москва, 2-я Останкинская ул., 3",
        "nearest_metro": "ВДНХ",
        "venue_latitude": 55.8213,
        "venue_longitude": 37.6169,
        "venue_hours": "Вс-Чт 13:00-02:00 · Пт-Сб 13:00-05:00",
        "venue_price": "депозит по зонам",
        "venue_format": "2 этажа · веранда · 3 VIP · караоке",
        "venue_phone": "+7 495 108-27-07",
        "venue_booking_url": "https://hp-vdnh.ru/",
        "venue_menu_url": "https://hp-vdnh.ru/menu",
        "venue_loyalty_title": "VDNH Guest Card",
        "venue_loyalty_summary": "После регистрации lounge даёт 300 welcome-бонусов, а дальше удерживает гостя через визиты, посадку и формат зон.",
        "articles": [
            {"id": "vdnh_bonus_news", "title": "300 приветственных бонусов за регистрацию", "subtitle": "На главной странице заведение сразу выводит welcome-оффер в своей системе лояльности.", "tag": "Акции", "image_url": "https://static.tildacdn.com/tild6239-6439-4265-b663-373031366132/DSC08521_1.jpg"},
            {"id": "vdnh_terrace_news", "title": "Веранда, VIP и вид на ВДНХ", "subtitle": "Большая terrace, три VIP-комнаты, проектор на втором уровне и сценарий для мероприятий.", "tag": "Новости", "image_url": "https://static.tildacdn.com/tild3532-3963-4133-a366-343665313731/sun.jpg"},
            {"id": "vdnh_rules_news", "title": "Правила посадки и депозиты по зонам", "subtitle": "Столы от 8 гостей, отдельные условия для VIP и веранды, плюс понятный тайминг брони.", "tag": "Важно", "image_url": "https://static.tildacdn.com/tild3931-3739-4033-b630-636538666662/DSC03966_resized.jpg"}
        ],
        "menu_highlights": [
            {"id": "vdnh_hookah_menu", "title": "Hookah menu", "subtitle": "Отдельный таб с кальянной картой и lounge-подачей.", "icon_name": "flame.fill"},
            {"id": "vdnh_kitchen", "title": "Авторская кухня", "subtitle": "Китайская, итальянская, японская, американская, русская и европейская кухни.", "icon_name": "fork.knife"},
            {"id": "vdnh_soft", "title": "Soft drinks", "subtitle": "Безалкогольный блок внутри меню вынесен отдельно.", "icon_name": "cup.and.saucer.fill"},
            {"id": "vdnh_bar", "title": "Alcoholic drinks", "subtitle": "Два контактных бара и отдельный алкогольный раздел.", "icon_name": "wineglass.fill"}
        ],
        "service_cards": [
            {"id": "vdnh_book", "title": "Открыть заведение", "subtitle": "Быстрый вход в сайт, бронь и loyalty-карту.", "icon_name": "calendar.badge.plus", "destination_url": "https://hp-vdnh.ru/"},
            {"id": "vdnh_menu_service", "title": "Открыть меню", "subtitle": "Сразу посмотреть кухню, бар и кальянные разделы.", "icon_name": "menucard.fill", "destination_url": "https://hp-vdnh.ru/menu"},
            {"id": "vdnh_rules_service", "title": "Правила и депозит", "subtitle": "VIP, веранда и условия посадки по зонам.", "icon_name": "doc.text.fill", "destination_url": "https://hp-vdnh.ru/rules"},
            {"id": "vdnh_call", "title": "Позвонить", "subtitle": "+7 495 108-27-07", "icon_name": "phone.fill", "destination_url": "tel://74951082707"}
        ],
    },
    {
        "brand_id": "hookahplace_studio",
        "title": "HookahPlace Studio",
        "category": "lounge",
        "accent_hex": "9CD8FF",
        "secondary_hex": "162333",
        "badge": "Music lounge",
        "tagline": "Lounge в Крылатском с живой музыкой, парковкой и большими спортивными трансляциями.",
        "summary": "По официальной странице HookahPlace Studio это московский lounge на Осеннем бульваре, где делают ставку на хороший кальянный отдых, живую музыку, DJ-сеты и трансляции матчей на большом проекторе. Для «Места» это полезный сценарий не только «куда зайти рядом», но и «куда идти под вечер и компанию».",
        "signature": "Сильная сторона места: не просто спокойная посадка, а вечерний lounge со сценарием музыки, парковки и матчей на большом экране.",
        "heritage": "В приложении HookahPlace Studio хорошо читается как понятный районный lounge, который можно рекомендовать через формат вечера, а не только через рекламу.",
        "best_for": "Подходит для rail'ов «куда пойти сегодня», «рядом», «с музыкой» и вечерних рекомендаций под компанию.",
        "lines": ["Живая музыка", "DJ-сеты", "Парковка", "Проектор", "Спортивные трансляции"],
        "highlights": ["Музыка", "Парковка", "Проектор"],
        "aliases": ["hookahplace studio", "hookah place studio", "hp studio", "крылатское hookahplace"],
        "hero_symbol": "music.note.house.fill",
        "logo_image_url": "https://api.russianhookah.ru/wp-content/uploads/2025/07/logo-hp-studio-red.png",
        "hero_image_url_src": "https://api.russianhookah.ru/wp-content/uploads/2024/07/1-my-hukaplejs-.jpg",
        "official_authors": ["HookahPlace Studio", "Hookah Place Studio", "HP Studio"],
        "venue_address": "Москва, Осенний бульвар, 10",
        "nearest_metro": "Крылатское",
        "venue_latitude": 55.7617,
        "venue_longitude": 37.4012,
        "venue_hours": "Пн-Чт, Вс 12:00-01:00 · Пт-Сб 12:00-04:00",
        "venue_price": "по брони",
        "venue_format": "живая музыка · проектор · парковка",
        "venue_phone": "+7 926 726-73-73",
        "venue_booking_url": "https://hookahplace.ru/places/hookahplace-studio/",
        "venue_menu_url": None,
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [
            {"id": "studio_live_music", "title": "Живая музыка и вечерние сеты", "subtitle": "Студия делает акцент не только на кальянах, но и на лайв-музыке, DJ и живом вечернем ритме.", "tag": "Новости", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/07/1-my-hukaplejs-.jpg"},
            {"id": "studio_sports", "title": "Матчи на большом проекторе", "subtitle": "Трансляции хоккея и футбола делают место понятным выбором под компанию и long-session формат.", "tag": "Формат", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2024/07/1-my-hukaplejs-.jpg"}
        ],
        "menu_highlights": [
            {"id": "studio_music", "title": "Живая музыка", "subtitle": "Лайв-выступления, DJ и вечерний lounge-ритм.", "icon_name": "music.note"},
            {"id": "studio_parking", "title": "Парковка", "subtitle": "Удобно заезжать на машине и не думать о долгом вечернем сценарии.", "icon_name": "parkingsign.circle.fill"},
            {"id": "studio_screen", "title": "Большой экран", "subtitle": "Хоккей и футбол на проекторе под компанию и кальян.", "icon_name": "sportscourt.fill"}
        ],
        "service_cards": [
            {"id": "studio_open", "title": "Открыть заведение", "subtitle": "Карточка lounge с адресом, часами работы и входом в бронь.", "icon_name": "calendar.badge.plus", "destination_url": "https://hookahplace.ru/places/hookahplace-studio/"},
            {"id": "studio_call", "title": "Позвонить", "subtitle": "+7 926 726-73-73", "icon_name": "phone.fill", "destination_url": "tel://79267267373"}
        ],
    },
    {
        "brand_id": "hookahplace_urban",
        "title": "HookahPlace Urban",
        "category": "lounge",
        "accent_hex": "B9F27C",
        "secondary_hex": "182212",
        "badge": "City lounge",
        "tagline": "Городской lounge на Одесской с кухней, видеоиграми и быстрым сценарием после работы.",
        "summary": "По официальной странице HookahPlace Urban это городской московский lounge на Одесской, где есть кухня, напитки, Wi-Fi и видеоигры. Для вкладки «Места» это хороший utilitarian place: близко, понятно, без лишней мистики, с быстрым входом в бронь и меню.",
        "signature": "Сильная сторона места: не событийный шум, а удобный городской формат для короткого или спонтанного визита.",
        "heritage": "Внутри приложения HookahPlace Urban полезен как честный пример «куда зайти рядом после работы» с понятным сервисным набором.",
        "best_for": "Подходит для rail'ов «рядом», «после работы», «есть кухня» и «без длинного онбординга».",
        "lines": ["Кухня", "Напитки", "Видеоигры", "Wi-Fi", "Telegram-бронь"],
        "highlights": ["Кухня", "Видеоигры", "Рядом после работы"],
        "aliases": ["hookahplace urban", "hookah place urban", "hp urban", "одесская hookahplace"],
        "hero_symbol": "building.2.crop.circle.fill",
        "logo_image_url": "https://hookahplace.ru/logo.png",
        "hero_image_url_src": "https://api.russianhookah.ru/wp-content/uploads/2023/07/641c4cfa70a6c.jpg",
        "official_authors": ["HookahPlace Urban", "Hookah Place Urban", "HP Urban"],
        "venue_address": "Москва, Одесская улица, 2",
        "nearest_metro": "Севастопольская",
        "venue_latitude": 55.6727,
        "venue_longitude": 37.5886,
        "venue_hours": "Пн-Чт 11:00-00:00 · Пт 11:00-02:00 · Сб 13:00-02:00 · Вс 13:00-00:00",
        "venue_price": "по брони",
        "venue_format": "кухня · видеоигры · city lounge",
        "venue_phone": "+7 900 555-44-33",
        "venue_booking_url": "https://hookahplace.ru/places/hookahplace-urban/",
        "venue_menu_url": "https://hpurban.ru",
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [
            {"id": "urban_city", "title": "Городской формат без перегруза", "subtitle": "Urban собирает вокруг себя удобный сценарий: кухня, напитки, игры и быстрая бронь.", "tag": "Формат", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2023/07/641c4cfa70a6c.jpg"}
        ],
        "menu_highlights": [
            {"id": "urban_food", "title": "Есть кухня", "subtitle": "Не только кальян, но и полноценный городской сценарий с едой.", "icon_name": "fork.knife"},
            {"id": "urban_games", "title": "Видеоигры", "subtitle": "Подходит для короткого визита, компании и after-work формата.", "icon_name": "gamecontroller.fill"},
            {"id": "urban_fast", "title": "Быстрый вход", "subtitle": "Понятный utilitarian lounge без лишней усложнённой подачи.", "icon_name": "bolt.fill"}
        ],
        "service_cards": [
            {"id": "urban_book", "title": "Открыть заведение", "subtitle": "Карточка места с бронью и часами работы.", "icon_name": "calendar.badge.plus", "destination_url": "https://hookahplace.ru/places/hookahplace-urban/"},
            {"id": "urban_menu", "title": "Сайт Urban", "subtitle": "Быстрый вход на отдельный сайт заведения.", "icon_name": "menucard.fill", "destination_url": "https://hpurban.ru"},
            {"id": "urban_call", "title": "Позвонить", "subtitle": "+7 900 555-44-33", "icon_name": "phone.fill", "destination_url": "tel://79005554433"}
        ],
    },
    {
        "brand_id": "hookahplace_rockstar",
        "title": "HookahPlace RockStar",
        "category": "lounge",
        "accent_hex": "FF8A78",
        "secondary_hex": "231414",
        "badge": "Concept lounge",
        "tagline": "Тематический rock'n'roll lounge на Сухаревской с кухней, напитками и сильным характером пространства.",
        "summary": "По официальной странице HookahPlace RockStar это концептуальный lounge в центре Москвы, где рок-н-ролльный интерьер, барная карта, китайские чаи и кальяны собраны в один узнаваемый сценарий. Для «Места» это отличный кейс того, как рекомендовать не просто район, а атмосферу.",
        "signature": "Сильная сторона места: характер. Это не просто ещё один lounge, а точка со своим чётким visual tone и vibe.",
        "heritage": "В приложении RockStar может работать как пример recommendation по вайбу: куда пойти, если хочется не просто кальян, а место с ярким настроением.",
        "best_for": "Подходит для rail'ов «с характером», «центр», «вечерний вайб» и подборок по атмосфере.",
        "lines": ["Rock'n'roll интерьер", "Барная карта", "Китайские чаи", "Кухня", "Видеоигры"],
        "highlights": ["Концепт", "Центр", "Кухня"],
        "aliases": ["hookahplace rockstar", "hookah place rockstar", "rockstar hookahplace", "сухаревская hookahplace"],
        "hero_symbol": "guitars.fill",
        "logo_image_url": "https://hookahplace.ru/logo.png",
        "hero_image_url_src": "https://api.russianhookah.ru/wp-content/uploads/2023/07/641c4cfa70a6c.jpg",
        "official_authors": ["HookahPlace RockStar", "Hookah Place RockStar", "HP RockStar"],
        "venue_address": "Москва, Большой Сухаревский переулок, 5с2",
        "nearest_metro": "Сухаревская",
        "venue_latitude": 55.7725,
        "venue_longitude": 37.6306,
        "venue_hours": "Пн-Чт, Вс 14:00-02:00 · Пт-Сб 14:00-04:00",
        "venue_price": "по брони",
        "venue_format": "центр · кухня · bar lounge",
        "venue_phone": "+7 495 145-88-28",
        "venue_booking_url": "https://hookahplace.ru/places/hookahplace-rockstar/",
        "venue_menu_url": None,
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [
            {"id": "rockstar_concept", "title": "Концептуальный lounge в центре", "subtitle": "Кирпич, бетон, красный бархат и рок-н-ролл делают место не про сервисный минимум, а про атмосферу.", "tag": "Новости", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2023/07/641c4cfa70a6c.jpg"},
            {"id": "rockstar_bar", "title": "Бар, чаи и кальянный вечер", "subtitle": "Барная карта и китайские чаи усиливают сценарий долгого вечернего отдыха.", "tag": "Меню", "image_url": "https://api.russianhookah.ru/wp-content/uploads/2023/07/641c4cfa70a6c.jpg"}
        ],
        "menu_highlights": [
            {"id": "rockstar_vibe", "title": "Rock'n'roll vibe", "subtitle": "Сильный характер пространства и понятный вечерний сценарий.", "icon_name": "music.mic"},
            {"id": "rockstar_bar", "title": "Бар и китайские чаи", "subtitle": "Место работает не только как кальянная, но и как барный lounge.", "icon_name": "wineglass.fill"},
            {"id": "rockstar_city", "title": "Центр Москвы", "subtitle": "Легко положить в подборки по району и quick-night plans.", "icon_name": "location.fill"}
        ],
        "service_cards": [
            {"id": "rockstar_open", "title": "Открыть заведение", "subtitle": "Карточка lounge с бронью, адресом и форматом.", "icon_name": "calendar.badge.plus", "destination_url": "https://hookahplace.ru/places/hookahplace-rockstar/"},
            {"id": "rockstar_call", "title": "Позвонить", "subtitle": "+7 495 145-88-28", "icon_name": "phone.fill", "destination_url": "tel://74951458828"}
        ],
    },
    {
        "brand_id": "myata_tulskaya",
        "title": "Мята Тульская",
        "category": "lounge",
        "accent_hex": "A8F55F",
        "secondary_hex": "15220F",
        "badge": "Network lounge",
        "tagline": "Сетевой lounge на Тульской с DJ, VIP-комнатами, кухней, PlayStation 5 и loyalty-логикой Мяты.",
        "summary": "По официальной странице Мята Тульская это lounge на Духовском переулке с кухней, VIP-комнатами, PS5, парковкой и событийной программой. На уровне продукта это полезный пример сетевого lounge, где recommendation может опираться не только на место, но и на понятную loyalty-систему бренда.",
        "signature": "Сильная сторона места: сетевой lounge-формат с понятными сервисами и уже встроенной loyalty-логикой бренда.",
        "heritage": "В приложении Мята Тульская помогает показать, как работают не только отдельные lounge, но и сетевые заведения со своей системой возврата и бонусов.",
        "best_for": "Подходит для rail'ов «с loyalty», «сеть», «VIP», «вечеринки» и как пример non-HookahPlace места в Москве.",
        "lines": ["DJ и вечеринки", "VIP-комнаты", "PlayStation 5", "Кухня", "Парковка", "Мята Loyalty"],
        "highlights": ["Loyalty", "VIP", "Сетевой lounge"],
        "aliases": ["мята тульская", "myata tulskaya", "myata lounge tulskaya", "мята lounge тульская"],
        "hero_symbol": "leaf.fill",
        "logo_image_url": None,
        "hero_image_url_src": "https://sf.imcsoft.ru/image/1122/109/109_1766747075587dbe304104532a90610e941321f6c3-optimization.jpg",
        "official_authors": ["Мята Тульская", "Myata Tulskaya", "Мята Lounge Тульская"],
        "venue_address": "Москва, Духовской переулок, 17с16",
        "nearest_metro": "Тульская",
        "venue_latitude": 55.7022,
        "venue_longitude": 37.6233,
        "venue_hours": "Пн-Чт, Вс 12:00-01:00 · Пт-Сб 14:00-04:00",
        "venue_price": "по брони",
        "venue_format": "VIP · DJ · кухня · сеть",
        "venue_phone": "+7 977 138-70-07",
        "venue_booking_url": "https://myataofficial.com/place/tulskaya",
        "venue_menu_url": "https://myataofficial.com/place/tulskaya",
        "venue_loyalty_title": "Мята Loyalty",
        "venue_loyalty_summary": "Сетевой loyalty-слой Мяты: welcome-баллы, кешбэк, рост уровня и возможность оплачивать часть счёта бонусами.",
        "articles": [
            {"id": "myata_tulskaya_event", "title": "DJ, вечеринки и событийный ритм", "subtitle": "Место работает не только как lounge, но и как событийная точка с понятным evening-loop.", "tag": "Новости", "image_url": "https://sf.imcsoft.ru/image/1122/109/109_1766747075587dbe304104532a90610e941321f6c3-optimization.jpg"},
            {"id": "myata_tulskaya_loyalty", "title": "Loyalty-система сети Мята", "subtitle": "Сетевая логика с баллами и привилегиями делает это место хорошим кейсом для вкладки «Места».", "tag": "Акции", "image_url": "https://sf.imcsoft.ru/image/1104/309/309_1692020978514c77ef6afffc1dae471d07ee09cd49.jpg"}
        ],
        "menu_highlights": [
            {"id": "myata_tulskaya_vip", "title": "VIP и сервис", "subtitle": "VIP-комнаты и более длинный вечерний сценарий под компанию.", "icon_name": "person.3.fill"},
            {"id": "myata_tulskaya_ps", "title": "PlayStation 5", "subtitle": "Подходит под компанию и social lounge usage.", "icon_name": "gamecontroller.fill"},
            {"id": "myata_tulskaya_loyalty", "title": "Мята Loyalty", "subtitle": "Привилегии и накопительная логика сети, понятная пользователю.", "icon_name": "star.circle.fill"}
        ],
        "service_cards": [
            {"id": "myata_tulskaya_open", "title": "Открыть заведение", "subtitle": "Официальная карточка lounge с бронью и услугами.", "icon_name": "calendar.badge.plus", "destination_url": "https://myataofficial.com/place/tulskaya"},
            {"id": "myata_tulskaya_menu", "title": "Открыть карточку Мяты", "subtitle": "Меню, новости и услуги заведения внутри сети.", "icon_name": "menucard.fill", "destination_url": "https://myataofficial.com/place/tulskaya"},
            {"id": "myata_tulskaya_call", "title": "Позвонить", "subtitle": "+7 977 138-70-07", "icon_name": "phone.fill", "destination_url": "tel://79771387007"}
        ],
    },
    # Non-partner lounges (test / filler entries)
    {
        "brand_id": "smoky_lab",
        "title": "Smoky Lab",
        "category": "lounge",
        "accent_hex": "8E7CC3",
        "secondary_hex": "28213F",
        "badge": "Lounge",
        "tagline": "Камерный кальян-бар в районе Красной Пресни.",
        "summary": "Небольшой lounge без партнёрской программы. Подходит для спокойной вечерней сессии.",
        "signature": "Атмосферное место, небольшая арома-карта.",
        "heritage": "Открылся в 2023, без сетевых связей.",
        "best_for": "Спокойные вечера, небольшие компании до 4 человек.",
        "lines": [],
        "highlights": ["Тихо", "Авторские миксы"],
        "aliases": ["smoky lab", "smokylab"],
        "hero_symbol": "smoke.fill",
        "logo_image_url": None,
        "hero_image_url_src": None,
        "official_authors": [],
        "venue_address": "Москва, ул. 1905 года, 7",
        "nearest_metro": "Улица 1905 года",
        "venue_latitude": 55.7628,
        "venue_longitude": 37.5665,
        "venue_hours": "Пн-Вс 15:00-02:00",
        "venue_price": None,
        "venue_format": "Красная Пресня · камерный",
        "venue_phone": None,
        "venue_booking_url": None,
        "venue_menu_url": None,
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [],
        "menu_highlights": [],
        "service_cards": [],
    },
    {
        "brand_id": "mist_bar",
        "title": "Mist Bar",
        "category": "lounge",
        "accent_hex": "5DADE2",
        "secondary_hex": "1A2E3D",
        "badge": "Lounge",
        "tagline": "Коктейль-bar + кальянная на Чистых прудах.",
        "summary": "Микс bar-формата и lounge: коктейли, закуски, кальян. Без партнёрки.",
        "signature": "Сочетание авторских коктейлей и кальяна.",
        "heritage": "Атмосфера нью-йоркского спикизи.",
        "best_for": "Вечера с коктейлями, после работы.",
        "lines": [],
        "highlights": ["Коктейли", "Спикизи"],
        "aliases": ["mist bar", "mistbar"],
        "hero_symbol": "wineglass.fill",
        "logo_image_url": None,
        "hero_image_url_src": None,
        "official_authors": [],
        "venue_address": "Москва, Чистопрудный б-р, 12",
        "nearest_metro": "Чистые пруды",
        "venue_latitude": 55.7621,
        "venue_longitude": 37.6428,
        "venue_hours": "Пн-Чт 18:00-02:00 · Пт-Сб до 04:00",
        "venue_price": None,
        "venue_format": "Чистые пруды · bar-lounge",
        "venue_phone": None,
        "venue_booking_url": None,
        "venue_menu_url": None,
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [],
        "menu_highlights": [],
        "service_cards": [],
    },
    {
        "brand_id": "ember_studio",
        "title": "Ember Studio",
        "category": "lounge",
        "accent_hex": "E67E22",
        "secondary_hex": "3D2414",
        "badge": "Lounge",
        "tagline": "Студийный кальян на Таганке.",
        "summary": "Фото-friendly lounge в лофт-формате, без бронь-URL и loyalty.",
        "signature": "Лофт-интерьер, отличная подсветка для фото.",
        "heritage": "Бывшая мастерская, переоборудована в 2024.",
        "best_for": "Инста-контент, небольшие ивенты.",
        "lines": [],
        "highlights": ["Лофт", "Фотогенично"],
        "aliases": ["ember studio", "ember"],
        "hero_symbol": "flame.fill",
        "logo_image_url": None,
        "hero_image_url_src": None,
        "official_authors": [],
        "venue_address": "Москва, ул. Таганская, 24",
        "nearest_metro": "Таганская",
        "venue_latitude": 55.7395,
        "venue_longitude": 37.6545,
        "venue_hours": "Пн-Вс 14:00-02:00",
        "venue_price": None,
        "venue_format": "Таганка · loft-lounge",
        "venue_phone": None,
        "venue_booking_url": None,
        "venue_menu_url": None,
        "venue_loyalty_title": None,
        "venue_loyalty_summary": None,
        "articles": [],
        "menu_highlights": [],
        "service_cards": [],
    },
]

# ---------------------------------------------------------------------------
# Image download helper
# ---------------------------------------------------------------------------
def download_image(src_url, dest_path):
    """Download image from src_url to dest_path. Returns True on success."""
    if not src_url:
        return False
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        req = urllib.request.Request(src_url, headers=headers)
        # Disable SSL verification
        import ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with urllib.request.urlopen(req, timeout=25, context=ctx) as resp:
            data = resp.read()
        if len(data) < 2048:
            print(f"  SKIP (too small {len(data)}B): {src_url}")
            return False
        with open(dest_path, "wb") as f:
            f.write(data)
        print(f"  Downloaded {len(data)//1024}KB -> {dest_path}")
        return True
    except Exception as e:
        print(f"  FAIL download {src_url}: {e}")
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import os
    db_url = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@db:5432/hookahmix")
    conn = psycopg2.connect(db_url)
    conn.autocommit = False
    cur = conn.cursor()

    seeded = 0
    img_ok = 0
    img_fail = 0

    for lounge in LOUNGES:
        bid = lounge["brand_id"]
        if bid in SKIP_IDS:
            print(f"SKIP {bid} (protected)")
            continue

        # --- image download ---
        src = lounge.get("hero_image_url_src")
        cover_url = None
        avatar_url = None
        hero_image_url = None

        if src:
            dest = f"{STATIC_DIR}/{bid}/cover.jpg"
            ok = download_image(src, dest)
            if ok:
                rehosted = f"{BASE_URL}/static/lounges/{bid}/cover.jpg"
                cover_url = rehosted
                avatar_url = rehosted
                hero_image_url = rehosted
                img_ok += 1
            else:
                img_fail += 1
                # fall back to original URL
                hero_image_url = src
        else:
            img_fail += 1

        # --- build profile_json ---
        profile = {
            "brand_id": bid,
            "title": lounge["title"],
            "category": lounge["category"],
            "accent_hex": lounge["accent_hex"],
            "secondary_hex": lounge["secondary_hex"],
            "badge": lounge["badge"],
            "tagline": lounge["tagline"],
            "summary": lounge["summary"],
            "signature": lounge["signature"],
            "heritage": lounge["heritage"],
            "best_for": lounge["best_for"],
            "lines": lounge["lines"],
            "highlights": lounge["highlights"],
            "aliases": lounge["aliases"],
            "hero_symbol": lounge["hero_symbol"],
            "logo_image_url": lounge["logo_image_url"],
            "hero_image_url": hero_image_url,
            "avatar_url": avatar_url,
            "cover_url": cover_url,
            "official_authors": lounge["official_authors"],
            "venue_address": lounge["venue_address"],
            "nearest_metro": lounge["nearest_metro"],
            "venue_latitude": lounge["venue_latitude"],
            "venue_longitude": lounge["venue_longitude"],
            "venue_hours": lounge["venue_hours"],
            "venue_price": lounge["venue_price"],
            "venue_format": lounge["venue_format"],
            "venue_phone": lounge["venue_phone"],
            "venue_booking_url": lounge["venue_booking_url"],
            "venue_menu_url": lounge["venue_menu_url"],
            "venue_loyalty_title": lounge["venue_loyalty_title"],
            "venue_loyalty_summary": lounge["venue_loyalty_summary"],
            "articles": lounge["articles"],
            "menu_highlights": lounge["menu_highlights"],
            "service_cards": lounge["service_cards"],
        }

        profile_json = json.dumps(profile, ensure_ascii=False)

        cur.execute("""
            INSERT INTO lounge_catalog (brand_id, profile_json, is_active, updated_at)
            VALUES (%s, %s::jsonb, true, now())
            ON CONFLICT (brand_id) DO UPDATE
              SET profile_json = EXCLUDED.profile_json,
                  is_active    = true,
                  updated_at   = now()
        """, (bid, profile_json))

        print(f"UPSERT {bid}")
        seeded += 1

    conn.commit()
    cur.close()
    conn.close()

    print(f"\n=== DONE ===")
    print(f"Lounges seeded:     {seeded}")
    print(f"Images rehosted:    {img_ok}")
    print(f"Images failed/null: {img_fail}")


if __name__ == "__main__":
    main()
