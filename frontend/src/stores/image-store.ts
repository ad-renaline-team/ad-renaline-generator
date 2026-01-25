
import type { GeneratingStatus, MODE } from "@/contracts/jobs-contract"
import { create, } from "zustand"
import { createJSONStorage, persist } from 'zustand/middleware'

type ImgState = {
    jobId: string | null
    mode: MODE
    selectedImageIdx: number | null
    imgsUrls: string[] | null
    status: GeneratingStatus
    isLoading: boolean
}

type ImgAction = {
    setJobId: (jobId: string | null) => void
    setMode: (mode: MODE) => void
    setSelectedImageIdx: (selectedImageIdx: number) => void
    setImgsUrls: (imgUrl: string[] | null) => void
    setStatus: (status: GeneratingStatus) => void
    setIsLoading: (isLoading: boolean) => void
}

export const useImageStore = create<ImgState & ImgAction>()(
    persist(
        (set) => ({
            imgsUrls: null,
            mode: "default",
            selectedImageIdx: null,
            jobId: null,
            status: "none",
            isLoading: false,
            setStatus: (status) => set({ status }),
            setMode: (mode) => set({ mode }),
            setSelectedImageIdx: (selectedImageIdx) => set({ selectedImageIdx }),
            setJobId: (jobId) => set({ jobId }),
            setImgsUrls: (imgsUrls) => set({ imgsUrls }),
            setIsLoading: (isLoading) => set({ isLoading }),
        }),
        {
            name: "imgs-storage",
            storage: createJSONStorage(() => localStorage),
            partialize: (state) => ({
                jobId: state.jobId,
                mode: state.mode,
                selectedImageIdx: state.selectedImageIdx,
                imgsUrls: state.imgsUrls,
                status: state.status,
            }),
        }
    )
)
