import type { CreateJobReq, GeneratingStatus, GetJobStatusRes } from "@/contracts/jobs-contract"
import { jobsService } from "@/sevices/jobs-service"
import { useState } from "react"

export const useJob = () => {
    const [status, setStatus] = useState<GeneratingStatus>("none")
    const [imgUrl, setImgUrl] = useState<string | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [isLoading, setIsLoading] = useState(false)


    const generateImage = async (data: CreateJobReq) => {
        setIsLoading(true)
        setError(null)
        setStatus("generating")

        try {
            const createTask = imgUrl ? await jobsService.retryJob(data) : await jobsService.createJob(data)

            const pollJobStatus = async (jobId: string, maxAttempts = 180): Promise<GetJobStatusRes> => {
                return new Promise((resolve, reject) => {
                    let attempts = 0

                    const pollInterval = setInterval(async () => {
                        attempts++

                        try {
                            const jobStatus = await jobsService.getJobStatus(jobId)
                            setStatus(jobStatus.status)

                            if (jobStatus.status === "done" && jobStatus.image_url) {
                                clearInterval(pollInterval)
                                resolve(jobStatus)
                            }
                            else if (jobStatus.status === "failed") {
                                clearInterval(pollInterval)
                                reject(new Error("Job failed"))
                            }
                            else if (attempts >= maxAttempts) {
                                clearInterval(pollInterval)
                                reject(new Error("Max polling attempts reached"))
                            }
                        } catch (error) {
                            clearInterval(pollInterval)
                            reject(error)
                        }
                    }, 1000)
                })
            }

            const jobResult = await pollJobStatus(createTask.job_id)

            if (jobResult.image_url) {
                setImgUrl(jobResult.image_url)
                setStatus("done")
            }

        } catch (error) {
            console.error("Error generating image:", error)
            setError(error instanceof Error ? error.message : "Unknown error")
            setStatus("failed")
        } finally {
            setIsLoading(false)
        }
    }

    const reset = () => {
        setStatus("none")
        setImgUrl(null)
        setError(null)
    }

    return {
        status,
        imgUrl,
        error,
        isLoading,
        generateImage,
        reset
    }
}