
import type { GeneratingStatus } from "@/contracts/jobs-contract"
import { create, } from "zustand"
import { createJSONStorage, persist } from 'zustand/middleware'

type ImgState = {
    jobId: string | null
    imgUrl: string | null
    status: GeneratingStatus
    isLoading: boolean
}

type ImgAction = {
    setJobId: (jobId: string | null) => void
    setImgUrl: (imgUrl: string | null) => void
    setStatus: (status: GeneratingStatus) => void
    setIsLoading: (isLoading: boolean) => void
}

export const useImageStore = create<ImgState & ImgAction>()(
    persist(
        (set) => ({
            imgUrl: null,
            jobId: null,
            status: "none",
            isLoading: false,
            setStatus: (status) => set({ status }),
            setJobId: (jobId) => set({ jobId }),
            setImgUrl: (imgUrl) => set({ imgUrl, }),
            setIsLoading: (isLoading) => set({ isLoading }),
        }),
        {
            name: "imgs-storage",
            storage: createJSONStorage(() => localStorage)
        }
    )
)