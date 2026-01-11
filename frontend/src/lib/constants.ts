import type { PromptStyle } from "@/contracts/jobs-contract";

export const PROMPT_STYLES: Record<PromptStyle, string> = {
    concept: "concept",
    person: "person",
    product: "product"
}