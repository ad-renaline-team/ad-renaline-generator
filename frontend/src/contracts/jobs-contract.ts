export type CreateJobReq = {
    prompt: string,
    style: PromptStyle,
    lang: string
}

export type PromptStyle = "product" | "concept" | "person"

export type CreateJobRes = {
    job_id: string
}

export type GeneratingStatus = "generating" | "done" | "none" | "failed"

export type GetJobStatusReq = string
export type GetJobStatusRes = {
    status: GeneratingStatus
    message?: string
    image_url?: string
}