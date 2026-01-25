import { fileService } from "@/services/file-service";

export const useFile = () => {
    const downloadImage = async (imgUrl: string, imgIdx: number) => {
        const filename = imgUrl.split("/").pop() || "";
        const baseName = filename.replace(/\.[^.]+$/, "");
        const jobId = baseName.replace(/_\d+$/, "");
        const blob = await fileService.getFile(jobId, imgIdx);
        const imageDataUrl = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = imageDataUrl;
        a.download = `${imgUrl.split("/").pop()}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    }
    return {
        downloadImage
    }
}
