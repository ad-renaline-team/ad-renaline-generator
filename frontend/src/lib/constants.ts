import type { LahguagesOR, PromptStyle } from "@/contracts/jobs-contract";
import { Palette, Pencil, Zap } from "lucide-react";

export const PROMPT_STYLES: Record<PromptStyle, string> = {
    concept: "concept",
    person: "person",
    product: "product"
}



export const LANGUAGES: Record<LahguagesOR, string> = {
    en: "Английский",
    es: "Испанский",
    fr: "Французский",
    pt: "Португальский",
    de: "Немецкий",
    it: "Итальянский",
    ru: "Русский",
    uk: "Украинский",
    pl: "Польский",
    nl: "Нидерландский",
    sv: "Шведский",
    no: "Норвежский",
    da: "Датский",
    fi: "Финский",
    cs: "Чешский",
} as const;

export const STORIES_LANGUAGES: LahguagesOR[] = [
    "en",
    "es",
    "fr",
    "pt",
    "de",
    "it",
    "ru",
    "uk",
    "pl",
    "nl",
    "sv",
    "no",
    "da",
    "fi",
    "cs"
];

export const DEFAULT_IMAGE_COUNT = 3;

export type Step = 1 | 2 | 3;

export const STEPS = [
    {
        id: 1 as Step,
        icon: Pencil,
        title: "Описание",
        description: "Опишите, что хотите создать",
    },
    {
        id: 2 as Step,
        icon: Palette,
        title: "Стиль",
        description: "Выберите художественный стиль",
    },
    {
        id: 3 as Step,
        icon: Zap,
        title: "Результат",
        description: "Получите и сохраните изображения",
    },
] as const;
