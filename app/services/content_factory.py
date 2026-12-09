"""
Content Factory — SMM-черновики для Ember и партнёрских лаунжей.

Генерирует пакеты (batch) постов через LLM (crm_ai._chat) на основе
lounge_catalog + ближайших событий. Соблюдает строгую политику:
реклама табака/кальяна/курения запрещена; акцент на атмосфере,
гостеприимстве, событиях, программе лояльности.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import text as sa_text
from sqlalchemy.orm import Session

from app.services.crm_ai import AIError, _chat, _extract_json, ai_enabled

_log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Список партнёрских brand_id, для которых генерируем партнёрские посты
# ---------------------------------------------------------------------------
_PARTNER_BRAND_IDS = [
    "garden_lounge_korolev",
    "myata_platinum",
    "magma_voice",
    "secret_yauza",
]

# ---------------------------------------------------------------------------
# Контент-политика (встраивается в каждый системный промпт)
# ---------------------------------------------------------------------------
POLICY = """
СТРОГАЯ ПОЛИТИКА КОНТЕНТА:
Реклама табака, кальяна, курения и никотина в РФ запрещена (ФЗ-15 / ФЗ-38).
НЕЛЬЗЯ: продвигать курение, описывать вкусы табака, призывать «покурить»,
делать кальян героем поста, показывать курящих людей, дым или кальянный прибор
в image_prompt. Нельзя использовать слова: кальян, табак, табачная смесь,
дым, затяжка, мундштук, чаша, калауд, уголь.
МОЖНО: атмосфера заведения, интерьер, музыка / живые выступления / DJ / KTV,
кухня и напитки (коктейли, чай, кофе), мастера как профессионалы гостеприимства,
программа лояльности и бонусы, специальные события, «куда пойти вечером»,
городской досуг. Тон Ember: тёплый, живой, без пошлости и канцелярита.
image_prompt: интерьер заведения, красивые коктейли, люди общаются,
вечерний город — явно «без кальяна, без курящих, без дыма».
Только факты из переданных данных, не выдумывать адреса, цены и события.
""".strip()

# ---------------------------------------------------------------------------
# Системный промпт SMM-редактора
# ---------------------------------------------------------------------------
_SYSTEM_PROMPT = f"""Ты — SMM-редактор Ember, мобильного приложения для любителей атмосферных вечеров.
Пишешь посты для Telegram-канала и Stories/Reels.
Возвращай ответ СТРОГО одним JSON-объектом без каких-либо пояснений вокруг.
JSON должен содержать ровно эти ключи:
{{
  "headline": "<заголовок поста, до 80 символов>",
  "caption": "<текст поста 150-300 символов, живым языком>",
  "hashtags": ["<тег1>", "<тег2>"],
  "image_prompt": "<описание иллюстрации на английском, 1-2 предложения>",
  "best_time": "<лучшее время публикации, например: пт 19:00 МСК>",
  "cta": "<призыв к действию, короткий>",
  "platform": "<telegram|instagram|reels>",
  "compliance_note": "<кратко: нет ли нарушений политики?>"
}}

{POLICY}
"""


# ---------------------------------------------------------------------------
# Построение брифов
# ---------------------------------------------------------------------------

def _load_catalog(db: Session) -> list[dict]:
    """Загружает активные лаунжи из lounge_catalog."""
    try:
        rows = db.execute(
            sa_text("SELECT brand_id, profile_json FROM lounge_catalog WHERE is_active = true")
        ).fetchall()
        result = []
        for row in rows:
            brand_id = row[0]
            pj = row[1]
            if isinstance(pj, str):
                try:
                    pj = json.loads(pj)
                except Exception:
                    pj = {}
            elif not isinstance(pj, dict):
                pj = {}
            result.append({"brand_id": brand_id, "profile": pj})
        return result
    except Exception as exc:
        _log.warning("content_factory: lounge_catalog read failed: %s", exc)
        return []


def _load_upcoming_events(db: Session, limit: int = 8) -> list[dict]:
    """Загружает ближайшие будущие события."""
    try:
        now = datetime.utcnow()
        rows = db.execute(
            sa_text(
                "SELECT id, title, subtitle, lounge_id, venue_title, starts_at, ends_at, kind "
                "FROM events WHERE starts_at >= :now ORDER BY starts_at LIMIT :lim"
            ),
            {"now": now, "lim": limit},
        ).fetchall()
        result = []
        for r in rows:
            result.append({
                "id": r[0],
                "title": r[1],
                "subtitle": r[2],
                "lounge_id": r[3],
                "venue_title": r[4],
                "starts_at": r[5].isoformat() if r[5] else None,
                "ends_at": r[6].isoformat() if r[6] else None,
                "kind": r[7],
            })
        return result
    except Exception as exc:
        _log.warning("content_factory: events read failed: %s", exc)
        return []


_BANNED_TITLE_WORDS = re.compile(
    r"(?:кальянн\w*|кальян\w*|табачн\w*|табак\w*|\bдым\w*|затяж\w*|мундштук\w*|"
    r"smoke\w*|hookah\w*|shisha\w*|никотин\w*|курени\w*|курит\w*)",
    re.IGNORECASE,
)


def _clean_title(title: str) -> str:
    """Убирает запрещённые слова из названия события (152-ФЗ / ФЗ-15)."""
    if not title:
        return title
    cleaned = _BANNED_TITLE_WORDS.sub("", title)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -—·,")
    return cleaned or title


def build_briefs(db: Session) -> list[dict]:
    """
    Строит ~13 брифов: Ember-канал + по 2 поста на каждый из партнёрских лаунжей.
    Возвращает list[dict] с полями: id, channel, brand_id (или None), kind, data.
    """
    catalog = _load_catalog(db)
    events = _load_upcoming_events(db)

    # Индекс лаунжей по brand_id для партнёрских брифов
    catalog_idx = {item["brand_id"]: item["profile"] for item in catalog}

    # В афишу — ТОЛЬКО события заведений из каталога (без сторонних концертов),
    # названия чистим от запрещённых слов (152-ФЗ / ФЗ-15).
    lounge_events = [ev for ev in events if ev.get("lounge_id") in catalog_idx]
    events_summary = [
        f"{_clean_title(ev['title'])} "
        f"({(catalog_idx.get(ev.get('lounge_id')) or {}).get('title') or ev.get('venue_title') or '?'}, "
        f"{ev['starts_at'][:10] if ev['starts_at'] else '?'})"
        for ev in lounge_events
    ]

    briefs: list[dict] = []

    # ---- Ember-канал (общий контент) ----
    ember_kinds = [
        {
            "kind": "afisha_week",
            "channel": "Ember / Telegram",
            "description": "Афиша недели: ближайшие события партнёров Ember",
            "data": {"events": events_summary},
        },
        {
            "kind": "why_ember_guest",
            "channel": "Ember / Telegram",
            "description": "Зачем приходить в заведения-партнёры Ember: атмосфера, бонусы, программа лояльности",
            "data": {"partners_count": len(catalog), "partner_names": list(catalog_idx.keys())[:6]},
        },
        {
            "kind": "tip_master",
            "channel": "Ember / Instagram",
            "description": "Как поблагодарить мастера через Ember: цифровые чаевые и доброжелательная атмосфера",
            "data": {},
        },
        {
            "kind": "evening_route",
            "channel": "Ember / Telegram",
            "description": "Маршрут вечера: как провести пятницу/субботу с Ember — выбор заведения, бронь, бонусы",
            "data": {"partners": list(catalog_idx.keys())[:4]},
        },
        {
            "kind": "venue_of_week",
            "channel": "Ember / Instagram",
            "description": "Заведение недели — выбираем из топ-партнёров Ember и рассказываем об атмосфере",
            "data": {"candidates": [
                {"brand_id": item["brand_id"], "title": item["profile"].get("title", item["brand_id"])}
                for item in catalog[:4]
            ]},
        },
    ]

    for idx, ek in enumerate(ember_kinds):
        briefs.append({
            "id": f"ember_{ek['kind']}_{idx}",
            "channel": ek["channel"],
            "brand_id": None,
            "kind": ek["kind"],
            "description": ek["description"],
            "data": ek["data"],
        })

    # ---- Партнёрские лаунжи: 2 поста каждый ----
    for brand_id in _PARTNER_BRAND_IDS:
        profile = catalog_idx.get(brand_id, {})
        title = profile.get("title", brand_id)
        city = profile.get("city", "")
        tagline = profile.get("tagline", "")
        highlights = profile.get("highlights", [])
        venue_format = profile.get("venue_format", "")
        loyalty_title = profile.get("venue_loyalty_title", "Программа лояльности")
        loyalty_summary = profile.get("venue_loyalty_summary", "")

        # Ближайшее событие для этого лаунжа
        brand_events = [ev for ev in events if ev.get("lounge_id") == brand_id]
        next_event = brand_events[0] if brand_events else None

        briefs.append({
            "id": f"partner_{brand_id}_atmosphere",
            "channel": f"{title} / Instagram",
            "brand_id": brand_id,
            "kind": "partner_atmosphere",
            "description": f"Атмосферный пост о заведении {title}: интерьер, настроение, вечер",
            "data": {
                "brand_id": brand_id,
                "title": title,
                "city": city,
                "tagline": tagline,
                "highlights": highlights[:5],
                "venue_format": venue_format,
                "nearest_event": next_event,
            },
        })
        briefs.append({
            "id": f"partner_{brand_id}_loyalty",
            "channel": f"{title} / Telegram",
            "brand_id": brand_id,
            "kind": "partner_loyalty",
            "description": f"Программа лояльности Ember в {title}: бонусы и привилегии для гостей",
            "data": {
                "brand_id": brand_id,
                "title": title,
                "loyalty_title": loyalty_title,
                "loyalty_summary": loyalty_summary,
                "tagline": tagline,
            },
        })

    _log.info("content_factory: built %d briefs", len(briefs))
    return briefs


# ---------------------------------------------------------------------------
# Генерация одного черновика
# ---------------------------------------------------------------------------

def generate_one(brief: dict) -> Optional[dict]:
    """
    Вызывает LLM для одного брифа. Возвращает dict с полями поста или None при ошибке.
    Не выбрасывает исключений наружу.
    """
    if not ai_enabled():
        _log.warning("content_factory: AI not configured, skipping brief %s", brief["id"])
        return None

    user_text = (
        f"Тема поста: {brief['description']}\n"
        f"Канал: {brief['channel']}\n"
        f"Данные: {json.dumps(brief['data'], ensure_ascii=False, indent=2)}\n\n"
        "Напиши пост строго по формату JSON из системного промпта. Только JSON, без текста вокруг."
    )

    try:
        raw = _chat(
            [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            max_tokens=600,
            temperature=0.7,
            timeout=90,
        )
    except AIError as exc:
        _log.warning("content_factory: LLM error for brief %s: %s", brief["id"], exc)
        return None

    parsed = _extract_json(raw)
    if not parsed:
        _log.warning("content_factory: no JSON in LLM response for brief %s", brief["id"])
        return None

    return {
        "headline": str(parsed.get("headline", ""))[:500],
        "caption": str(parsed.get("caption", ""))[:2000],
        "hashtags": parsed.get("hashtags", []) if isinstance(parsed.get("hashtags"), list) else [],
        "image_prompt": str(parsed.get("image_prompt", ""))[:1000],
        "best_time": str(parsed.get("best_time", ""))[:128],
        "cta": str(parsed.get("cta", ""))[:256],
        "platform": str(parsed.get("platform", "telegram"))[:32],
        "compliance_note": str(parsed.get("compliance_note", ""))[:512],
    }


# ---------------------------------------------------------------------------
# Batch-генерация
# ---------------------------------------------------------------------------

def generate_batch(db: Session, batch_id: str) -> int:
    """
    Генерирует все брифы и сохраняет черновики в content_drafts.
    Возвращает число созданных строк.

    Атомарная защита от дублей: pg advisory-lock (session-level, держится через
    per-brief commit'ы). При двойном клике стартуют два потока, но реально
    генерирует только взявший lock; второй сразу выходит (return 0).
    """
    locked = db.execute(
        sa_text("SELECT pg_try_advisory_lock(hashtext('ember_content_generate'))")
    ).scalar()
    if not locked:
        _log.info("content_factory: generation already running — skip batch %s", batch_id)
        return 0
    try:
        return _generate_batch_locked(db, batch_id)
    finally:
        try:
            db.execute(sa_text("SELECT pg_advisory_unlock(hashtext('ember_content_generate'))"))
            db.commit()
        except Exception:
            pass


def _generate_batch_locked(db: Session, batch_id: str) -> int:
    briefs = build_briefs(db)
    created = 0

    for brief in briefs:
        result = generate_one(brief)
        if result is None:
            _log.info("content_factory: brief %s skipped (LLM returned None)", brief["id"])
            continue

        try:
            db.execute(
                sa_text(
                    """
                    INSERT INTO content_drafts
                        (batch_id, brand_id, channel, platform, headline, caption,
                         hashtags, image_prompt, best_time, cta, status, compliance_note, created_at)
                    VALUES
                        (:batch_id, :brand_id, :channel, :platform, :headline, :caption,
                         CAST(:hashtags AS jsonb), :image_prompt, :best_time, :cta, 'draft', :compliance_note, now())
                    """
                ),
                {
                    "batch_id": batch_id,
                    "brand_id": brief.get("brand_id"),
                    "channel": brief.get("channel", ""),
                    "platform": result["platform"],
                    "headline": result["headline"],
                    "caption": result["caption"],
                    "hashtags": json.dumps(result["hashtags"], ensure_ascii=False),
                    "image_prompt": result["image_prompt"],
                    "best_time": result["best_time"],
                    "cta": result["cta"],
                    "compliance_note": result["compliance_note"],
                },
            )
            db.commit()
            created += 1
            _log.info("content_factory: inserted draft for brief %s (batch %s)", brief["id"], batch_id)
        except Exception as exc:
            _log.error("content_factory: DB insert failed for brief %s: %s", brief["id"], exc)
            try:
                db.rollback()
            except Exception:
                pass

    _log.info("content_factory: batch %s done, created %d drafts", batch_id, created)
    return created


# ---------------------------------------------------------------------------
# Telegram-постинг одобренных черновиков Ember-канала
# ---------------------------------------------------------------------------

def _compose_channel_text(caption: str, hashtags) -> str:
    """
    Собирает финальный текст поста для Telegram.
    hashtags может быть списком строк или JSON-строкой списка или None.
    """
    tags_list: list[str] = []
    if isinstance(hashtags, list):
        tags_list = [str(t) for t in hashtags if t]
    elif isinstance(hashtags, str) and hashtags.strip():
        try:
            parsed = json.loads(hashtags)
            if isinstance(parsed, list):
                tags_list = [str(t) for t in parsed if t]
        except (json.JSONDecodeError, ValueError):
            # Если строка не JSON — оставляем пустым (не ломаем пост)
            pass
    if tags_list:
        return caption + "\n\n" + " ".join(tags_list)
    return caption


def post_draft_to_channel(db: Session, draft_id: int) -> dict:
    """
    Публикует одобренный черновик Ember-канала в Telegram.

    Жёсткие гарды (ValueError с текстом):
    - черновик не найден
    - brand_id IS NOT NULL (партнёрский — не наш канал)
    - status == 'posted'  (идемпотентность)
    - status == 'rejected'
    - токен или chat_id не настроены в env

    При успехе: UPDATE status='posted', posted_at=now(); возвращает
    {"ok": True, "message_id": <int>}.
    При ошибке Telegram: поднимает ValueError с описанием (status не трогает).
    """
    from app.core.config import EMBER_CHANNEL_BOT_TOKEN, EMBER_CHANNEL_CHAT_ID

    # --- Загрузка черновика ---
    row = db.execute(
        sa_text(
            "SELECT id, brand_id, status, caption, hashtags "
            "FROM content_drafts WHERE id = :id"
        ),
        {"id": draft_id},
    ).fetchone()

    if row is None:
        raise ValueError("черновик не найден")

    _id, brand_id, status, caption, hashtags = row

    # --- Гарды ---
    if brand_id is not None:
        raise ValueError(
            "ботом публикуются только посты Ember-канала; "
            "пост заведения скопируйте в их канал вручную"
        )
    if status == "posted":
        raise ValueError("уже опубликован")
    if status == "rejected":
        raise ValueError("черновик отклонён")
    if status != "approved":
        raise ValueError(f"черновик не одобрен (текущий статус: {status})")

    # --- Env-гард ---
    if not EMBER_CHANNEL_BOT_TOKEN or not EMBER_CHANNEL_CHAT_ID:
        raise ValueError("Telegram-канал не настроен (env): EMBER_CHANNEL_BOT_TOKEN / EMBER_CHANNEL_CHAT_ID")

    # --- Сборка текста ---
    text = _compose_channel_text(caption or "", hashtags)

    # --- Telegram sendMessage (urllib, без parse_mode — чистый текст) ---
    api_url = f"https://api.telegram.org/bot{EMBER_CHANNEL_BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": EMBER_CHANNEL_CHAT_ID,
        "text": text,
        "disable_web_page_preview": True,
    }).encode("utf-8")

    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            resp_body = resp.read()
    except Exception as exc:
        raise ValueError(f"HTTP-ошибка при обращении к Telegram API: {exc}") from exc

    try:
        tg_resp = json.loads(resp_body)
    except Exception as exc:
        raise ValueError(f"Telegram вернул невалидный JSON: {exc}") from exc

    if not tg_resp.get("ok"):
        tg_desc = tg_resp.get("description", "нет описания")
        tg_code = tg_resp.get("error_code", "?")
        raise ValueError(f"Telegram API error {tg_code}: {tg_desc}")

    message_id = tg_resp.get("result", {}).get("message_id")

    # --- Обновляем статус только после подтверждения от Telegram ---
    db.execute(
        sa_text(
            "UPDATE content_drafts SET status = 'posted', posted_at = now() WHERE id = :id"
        ),
        {"id": _id},
    )
    db.commit()

    _log.info("content_factory: draft %d posted to Telegram, message_id=%s", _id, message_id)
    return {"ok": True, "message_id": message_id}


def auto_post_one_approved(db: Session) -> Optional[int]:
    """
    Дрип-джоба: берёт ОДИН одобренный черновик Ember-канала (старейший),
    публикует его, возвращает id. Если нет подходящих — возвращает None.
    """
    row = db.execute(
        sa_text(
            "SELECT id FROM content_drafts "
            "WHERE status = 'approved' AND brand_id IS NULL "
            "ORDER BY created_at ASC LIMIT 1"
        )
    ).fetchone()

    if row is None:
        _log.info("content_factory: auto_post_one_approved — нет одобренных черновиков Ember-канала")
        return None

    draft_id = row[0]
    post_draft_to_channel(db, draft_id)
    return draft_id
