import type { CreateJobReq, GetJobStatusRes } from "@/contracts/jobs-contract"
import { jobsService } from "@/services/jobs-service"
import { useImageStore } from "@/stores/image-store"
import { useEffect, useState } from "react"

export const useJob = () => {
    const {
        jobId,
        mode,
        selectedImageIdx,
        imgsUrls,
        isLoading,
        status,
        setJobId,
        setMode,
        setSelectedImageIdx,
        setImgsUrls,
        setStatus,
        setIsLoading
    } = useImageStore(state => state)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        (async () => {
            if (jobId && status === "generating") {
                setIsLoading(true)

                try {
                    const jobResult = await pollJobStatus(jobId)
                    if (jobResult.image_paths) {
                        setImgsUrls(jobResult.image_paths)
                        setStatus("done")
                    }
                } catch (error) {
                    console.error("Error generating image:", error)
                    setError(error instanceof Error ? error.message : "Unknown error")
                    setStatus("failed")
                } finally {
                    setIsLoading(false)
                    setJobId(null)
                }
            }
        })()
    }, [])


    const pollJobStatus = async (jobId: string, maxAttempts = 360): Promise<GetJobStatusRes> => {
        return new Promise((resolve, reject) => {
            let attempts = 0

            const pollInterval = setInterval(async () => {
                attempts++

                try {
                    const jobStatus = await jobsService.getJobStatus(jobId)
                    setStatus(jobStatus.status)

                    if (jobStatus.status === "done" && jobStatus.image_paths) {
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


    const generateImage = async (data: CreateJobReq, upgrade: boolean) => {
        setIsLoading(true)
        setError(null)
        setStatus("generating")

        try {
            const storiesMode = mode === "stories"
            const createTask = imgsUrls && upgrade
                ? await jobsService.retryJob(data, { storiesMode })
                : await jobsService.createJob(data, { storiesMode })
            setJobId(createTask.job_id)
            const jobResult = await pollJobStatus(createTask.job_id)

            if (jobResult.image_paths) {
                setImgsUrls(jobResult.image_paths)
                setStatus("done")
            }

        } catch (error) {
            console.error("Error generating image:", error)
            setError(error instanceof Error ? error.message : "Unknown error")
            setStatus("failed")
        } finally {
            setIsLoading(false)
            setJobId(null)
        }
    }

    const reset = () => {
        setStatus("none")
        setImgsUrls(null)
        setError(null)
        setJobId(null)
        setIsLoading(false)
    }

    return {
        status,
        mode,
        selectedImageIdx,
        imgsUrls,
        error,
        isLoading,
        generateImage,
        setMode,
        setSelectedImageIdx,
        reset,
    }
}
