export type CreateJobReq = {
    prompt: string,
    style: PromptStyle,
    languages: LahguagesOR[]
}

export type PromptStyle = "product" | "concept" | "person"

export type MODE = "default" | "stories"

export type LahguagesOR = "ru" | "en" | "de"

export const LanguagesAND = {
    ru: "Русский",
    en: "Английский",
    de: "Немецкий"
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