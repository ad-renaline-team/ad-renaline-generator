export type CreateJobReq = {
    prompt: string,
    style: PromptStyle,
    languages: LahguagesOR[]
}

export type PromptStyle = "product" | "concept" | "person"

export type MODE = "default" | "stories"

export type LahguagesOR =
    | "en"
    | "es"
    | "fr"
    | "pt"
    | "de"
    | "it"
    | "ru"
    | "uk"
    | "pl"
    | "nl"
    | "sv"
    | "no"
    | "da"
    | "fi"
    | "cs"

export const LanguagesAND = {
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
    cs: "Чешский"
} as const;

export type LanguagesAND = typeof LanguagesAND[keyof typeof LanguagesAND];

export type CreateJobRes = {
    job_id: string
}

export type GeneratingStatus = "generating" | "done" | "none" | "failed"

export type GetJobStatusReq = string
export type GetJobStatusRes = {
    status: GeneratingStatus
    message?: string
    image_paths?: string[]
}
