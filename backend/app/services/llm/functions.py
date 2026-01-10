DECOMPOSER_FUNCTION = {
    "name": "save_decomposed_prompt",
    "description": "Splits user request into image prompt (English visuals) and text prompt (Russian facts). CRITICAL: Brand names and prices go ONLY to text_prompt, NEVER to image_prompt. User's 'без X' becomes 'X' in negative (not 'no X').",
    "parameters": {
        "type": "object",
        "properties": {
            "image_prompt": {
                "type": "string",
                "description": "English visual tags only. What camera photographs: objects, style, mood, colors, lighting. FORBIDDEN: brand names (even translated), prices, discounts, time, Cyrillic. For EDIT: visual changes only, empty if none."
            },
            "image_negative": {
                "type": "string",
                "description": "English exclusion tags. User's 'без X' -> single noun 'X' (NOT 'no X'). NEVER put things user WANTS. Base: 'low quality, blurry, ugly, deformed, text, letters, words, typography, watermark'."
            },
            "text_prompt": {
                "type": "string",
                "description": "Russian semicolon-separated. ALL brands, prices, discounts, time, audience go HERE. Position: 'позиция текста: VALUE' only if user specified. For EDIT: modifiers (короче; агрессивнее)."
            }
        },
        "required": ["image_prompt", "image_negative", "text_prompt"]
    },
    "few_shot_examples": [
        {
            "request": "барбершоп TopCut, брутальный стиль, тёмные тона, работаем 24/7, скидка 20%, без пафоса, надпись слева",
            "params": {
                "image_prompt": "high quality, detailed, professional, advertisement composition, copy space, barbershop interior, brutal masculine style, dark tones, exposed brick walls, moody lighting",
                "image_negative": "low quality, blurry, ugly, deformed, text, letters, words, typography, watermark, pompous, luxurious, flashy, elegant",
                "text_prompt": "барбершоп TopCut; работаем 24/7; скидка 20%; позиция текста: left"
            }
        },
        {
            "request": "клуб Ретроволна, synthwave, неон, дождь, киберпанк",
            "params": {
                "image_prompt": "synthwave aesthetic, neon lights, cyberpunk vibe, rainy atmosphere, wet streets, neon reflections, night city, purple and pink glow",
                "image_negative": "text, letters, words, typography, watermark, daylight, natural, muted colors, clean, corporate",
                "text_prompt": "клуб Ретроволна"
            }
        },
        {
            "request": "стоматология БелаяУлыбка, скидка 50%, рентген бесплатно, для детей от 3 лет",
            "params": {
                "image_prompt": "high quality, detailed, professional, advertisement composition, copy space, dental clinic interior, modern equipment, bright clean space, friendly atmosphere",
                "image_negative": "low quality, blurry, ugly, deformed, text, letters, words, typography, watermark, scary, painful, dark",
                "text_prompt": "стоматология БелаяУлыбка; скидка 50%; рентген бесплатно; для детей от 3 лет"
            }
        },
        {
            "request": "сделай ярче, добавь людей, текст покороче",
            "params": {
                "image_prompt": "brighter lighting, vibrant colors, people, customers",
                "image_negative": "",
                "text_prompt": "короче"
            }
        },
        {
            "request": "добавь скидку 30%, сделай темнее",
            "params": {
                "image_prompt": "darker tones, moody lighting, shadows",
                "image_negative": "",
                "text_prompt": "добавить скидку 30%"
            }
        }
    ]
}

COPYWRITER_FUNCTION = {
    "name": "save_banner_text",
    "description": "Creates banner copy from facts. CRITICAL: Brand ONLY in title, NEVER in subtitle/body. Subtitle is emotional (no facts/prices). Body weaves facts naturally (not 'X. Y. Z.'). On 'сократи' — actually reduce 50%+.",
    "parameters": {
        "type": "object",
        "properties": {
            "text_title": {
                "type": "string",
                "description": "Brand + hook, 2-5 words. Brand appears HERE ONLY. Formats: 'Brand — хук', 'Хук? Brand.', 'Brand: хук'. On rewrite: different format."
            },
            "text_subtitle": {
                "type": "string",
                "description": "Emotional customer promise, 3-8 words. FORBIDDEN: brand name, prices, numbers. About reader: 'твой', 'для тебя'."
            },
            "text_body": {
                "type": "string",
                "description": "Facts as narrative + CTA, 1-2 sentences. FORBIDDEN: brand name. Not dry listing. On 'сократи': reduce word count 50%+."
            },
            "text_position": {
                "type": "string",
                "description": "From input or preserve. Empty if not specified.",
                "enum": ["", "left", "center", "right", "top_left", "top_center", "top_right", "bottom_left", "bottom_center", "bottom_right"]
            }
        },
        "required": ["text_title", "text_subtitle", "text_body", "text_position"]
    },
    "few_shot_examples": [
        {
            "request": "парфюм L'Essence; скидка 30%; бесплатная доставка; позиция текста: right",
            "params": {
                "text_title": "L'Essence — аромат, который запомнят",
                "text_subtitle": "Оставь свой след",
                "text_body": "Скидка 30% и бесплатная доставка на весь ассортимент.",
                "text_position": "right"
            }
        },
        {
            "request": "зоомагазин ЧетыреЛапы; корм и игрушки; доставка",
            "params": {
                "text_title": "ЧетыреЛапы — всё для питомца",
                "text_subtitle": "Твой любимец будет счастлив",
                "text_body": "Корм, игрушки и всё необходимое с доставкой.",
                "text_position": ""
            }
        },
        {
            "request": "короче; агрессивнее",
            "params": {
                "text_title": "TopCut. Твой стиль.",
                "text_subtitle": "Хватит откладывать",
                "text_body": "От 1200р. Записывайся.",
                "text_position": "left"
            }
        },
        {
            "request": "сократи вдвое",
            "params": {
                "text_title": "TopCut — стиль",
                "text_subtitle": "Время меняться",
                "text_body": "От 1200р до 23:00.",
                "text_position": "left"
            }
        },
        {
            "request": "ывапролджэ",
            "params": {
                "text_title": "",
                "text_subtitle": "",
                "text_body": "",
                "text_position": ""
            }
        }
    ]
}
